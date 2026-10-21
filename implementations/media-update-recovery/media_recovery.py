#!/usr/bin/python3
"""Replicate completed media VM backups, verifying before exposing completion logs."""
import pathlib,json,subprocess,time,fcntl,os,hashlib,shutil,importlib.util,importlib.machinery
BASE=pathlib.Path('/var/lib/daemon/media-recovery');VMIDS=(529,531,532)
def cmd(*a):return subprocess.check_output(a,text=True,stderr=subprocess.PIPE,timeout=45).strip()
def save(r):
 p=BASE/'current.json';q=p.with_suffix('.tmp');q.write_text(json.dumps(r,indent=2)+'\n');q.chmod(0o600);q.replace(p)
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def copy(source,target):
 before=source.stat();h=hashlib.sha256();n=0;start=time.monotonic();tmp=target.with_name(target.name+'.daemon-partial')
 assert not tmp.exists(),'Existing partial requires review'
 if target.exists():
  assert target.stat().st_size==before.st_size and digest(source)==digest(target),'Destination differs; retained for review'
  return
 try:
  with source.open('rb') as src,tmp.open('xb') as dst:
   tmp.chmod(0o600)
   while block:=src.read(4*1024**2):
    dst.write(block);h.update(block);n+=len(block);time.sleep(max(0,n/(50*1024**2)-(time.monotonic()-start)))
   dst.flush();os.fsync(dst.fileno())
  after=source.stat();assert (before.st_size,before.st_mtime_ns)==(after.st_size,after.st_mtime_ns)
  assert n==before.st_size and digest(tmp)==h.hexdigest()
  tmp.replace(target)
 finally:tmp.unlink(missing_ok=True)
def main():
 BASE.mkdir(parents=True,exist_ok=True,mode=0o700)
 loader=importlib.machinery.SourceFileLoader('critical','/usr/local/sbin/daemon-critical-backup-replica');spec=importlib.util.spec_from_loader(loader.name,loader);critical=importlib.util.module_from_spec(spec);loader.exec_module(critical)
 with (BASE/'lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  rows=json.loads(cmd('pvesh','get','/nodes/forge-01/storage/BACKUP/content','--content','backup','--output-format','json'))
  cfg=json.loads(cmd('pvesh','get','/storage/backup-caladan','--output-format','json'))
  dest=pathlib.Path('/mnt/pve/backup-caladan/dump');mount=json.loads(cmd('findmnt','-J','-T',str(dest),'-o','SOURCE,FSTYPE,OPTIONS'))['filesystems'][0]
  assert mount['fstype']=='cifs' and 'seal' in mount['options'].split(',')
  assert mount['source']=='//'+cfg['server']+'/'+cfg['share']
  selected=[]
  for vm in VMIDS:
   row=max([x for x in rows if x.get('vmid')==vm],key=lambda x:x['ctime']);assert 0<=time.time()-row['ctime']<48*3600
   src=pathlib.Path(cmd('pvesm','path',row['volid']));assert src.parent==pathlib.Path('/mnt/pve/BACKUP/dump') and not src.is_symlink()
   log=src.with_suffix('').with_suffix('.log');assert log.is_file() and ('Finished Backup of VM '+str(vm)) in log.read_text(errors='replace')[-12000:]
   selected.append((vm,src,log))
  assert shutil.disk_usage(dest).free>sum(src.stat().st_size for _,src,_ in selected)+20*1024**3
  r={'state':'copying','started_at':time.time(),'verified_vmids':[],'rate_mib_s':50};save(r)
  try:
   for vm,src,log in selected:
    target=dest/src.name;copy(src,target);critical.verify_archive(target,vm)
    copy(log,dest/log.name) # A completion log is exposed only after archive verification.
    r['verified_vmids'].append(vm);save(r)
   for vm in VMIDS:cmd('pvesm','prune-backups','backup-caladan','--keep-last','5','--type','qemu','--vmid',str(vm))
   r.update(state='verified',completed_at=time.time());save(r)
  except Exception as e:r.update(state='failed',error_type=type(e).__name__,failed_at=time.time());save(r);raise
if __name__=='__main__':
 try:main()
 except BlockingIOError:raise
 except Exception as e:
  BASE.mkdir(parents=True,exist_ok=True,mode=0o700);save({'state':'failed','error_type':type(e).__name__,'observed_at':time.time()});raise
