"""Preserve and verify one post-cutover backup; never delete prior recovery sets."""
import pathlib,subprocess,json,hashlib,os,time
os.umask(0o077)
R=pathlib.Path('/var/lib/daemon/controller-replacement')
c=json.loads((R/'cutover.json').read_text());assert c['state']=='cutover_verified'
assert os.path.ismount('/mnt/pve/BACKUP') and os.path.ismount('/mnt/pve/backup-caladan') and os.path.ismount('/var/lib/daemon/off-arrakis-recovery')
src=max(pathlib.Path('/mnt/pve/BACKUP/dump').glob('vzdump-qemu-523-*.vma.zst'),key=lambda p:p.stat().st_mtime)
assert src.stat().st_mtime>c['completed_at']
log=src.with_suffix('').with_suffix('.log');assert 'Finished Backup of VM 523' in log.read_text()[-5000:]
local=pathlib.Path('/var/lib/daemon/off-arrakis-recovery/controller-promotions')/str(int(time.time()));local.mkdir(parents=True,mode=0o700)
remote=pathlib.Path('/mnt/pve/backup-caladan/dump')
for base in [local,remote]:assert __import__('shutil').disk_usage(base).free>src.stat().st_size+8*1024**3
receipt={'state':'copying','started_at':time.time(),'pruning':False,'source_archive':src.name}
def save():(R/'post-cutover-recovery.json').write_text(json.dumps(receipt,indent=2))
def copy(a,b):
 before=a.stat();h=hashlib.sha256()
 with a.open('rb') as i,b.open('xb') as o:
  for block in iter(lambda:i.read(8*1024**2),b''):h.update(block);o.write(block)
  o.flush();os.fsync(o.fileno())
 after=a.stat();assert (before.st_size,before.st_mtime_ns)==(after.st_size,after.st_mtime_ns)
 with b.open('rb') as i:assert hashlib.file_digest(i,'sha256').hexdigest()==h.hexdigest()
 return {'bytes':before.st_size,'sha256':h.hexdigest()}
try:
 save();receipt['local']=copy(src,local/src.name);copy(log,local/log.name);receipt['state']='native_archive_verification';save()
 decoder=subprocess.Popen(['zstd','-dc','--',str(local/src.name)],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
 try:r=subprocess.run(['vma','verify','-'],stdin=decoder.stdout,capture_output=True,timeout=600)
 finally:decoder.stdout.close()
 decoder.wait(timeout=20);assert r.returncode==0 and decoder.returncode==0
 receipt['native_vma_verified']=True;receipt['state']='caladan_copy';save()
 target=remote/src.name
 if target.exists():
  with target.open('rb') as i:assert hashlib.file_digest(i,'sha256').hexdigest()==receipt['local']['sha256']
  receipt['caladan']={'existing_identical':True,**receipt['local']}
 else:
  temp=remote/(src.name+'.controller-promotion-partial');receipt['caladan']=copy(local/src.name,temp);assert not target.exists();os.link(temp,target);temp.unlink()
 if not (remote/log.name).exists():copy(log,remote/log.name)
 receipt.update(state='verified',completed_at=time.time(),local_directory=str(local),caladan_archive=str(target));save();(local/'manifest.json').write_text(json.dumps(receipt,indent=2))
except Exception:
 receipt.update(state='failed',failed_at=time.time());save();raise
