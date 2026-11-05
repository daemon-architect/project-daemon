"""Guarded ownership-only protection of the observed Prometheus configuration."""
import argparse,hashlib,json,os,pathlib,stat,subprocess,time
DIRS=('/etc/prometheus','/etc/prometheus/rules')
FILES=('/etc/prometheus/prometheus.yml','/etc/systemd/system/prometheus.service','/etc/systemd/system/prometheus.service.d/05-access-control.conf')+tuple('/etc/prometheus/rules/'+n+'.yml' for n in ('daemon-capture-health','daemon-critical-replica','daemon-email-delivery','daemon-forge-backup','daemon-monitoring-supervision','daemon-security-onion','daemon'))
class Stop(ValueError):pass

def plan(profile):
 if not isinstance(profile,dict) or set(profile)!={'sha256'} or not isinstance(profile['sha256'],dict) or set(profile['sha256'])!=set(FILES):raise Stop('profile_scope')
 for h in profile['sha256'].values():
  if not isinstance(h,str) or len(h)!=64 or any(c not in '0123456789abcdef' for c in h):raise Stop('profile_hash')
 return [{'path':p,'uid':0,'gid':0,'mode':493 if p in DIRS else 420,'sha256':profile['sha256'].get(p)} for p in DIRS+FILES]

def snapshot(rows):
 out=[]
 for r in rows:
  p=pathlib.Path(r['path']);s=p.lstat();directory=r['path'] in DIRS
  for parent in p.parents:
   ps=parent.lstat()
   if not stat.S_ISDIR(ps.st_mode) or ps.st_mode&0o002 or str(parent) not in DIRS and (ps.st_uid!=0 or ps.st_mode&0o022):raise Stop('unsafe_parent')
  if (not stat.S_ISDIR(s.st_mode) if directory else not stat.S_ISREG(s.st_mode) or s.st_nlink!=1) or s.st_mode&0o002 or 'system.posix_acl_access' in os.listxattr(p,follow_symlinks=False):raise Stop('unsafe_metadata')
  if r['sha256']:
   fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
   with os.fdopen(fd,'rb') as f:
    before=os.fstat(f.fileno())
    if not stat.S_ISREG(before.st_mode) or before.st_size>262144:raise Stop('source_boundary')
    digest=hashlib.file_digest(f,'sha256').hexdigest();after=os.fstat(f.fileno())
   ident=lambda x:(x.st_dev,x.st_ino,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
   if digest!=r['sha256'] or ident(s)!=ident(before) or ident(before)!=ident(after) or ident(after)!=ident(p.lstat()):raise Stop('source_changed')
  out.append({'path':r['path'],'uid':s.st_uid,'gid':s.st_gid,'mode':stat.S_IMODE(s.st_mode),'dev':s.st_dev,'ino':s.st_ino,'sha256':r['sha256']})
 return out

def run(args):return subprocess.run(args,capture_output=True,text=True,timeout=30,env={**os.environ,'LC_ALL':'C'})
def process(runner=run):
 q=runner(['systemctl','show','prometheus.service','-p','ActiveState','-p','MainPID','-p','ActiveEnterTimestampMonotonic'])
 d=dict(x.split('=',1) for x in q.stdout.splitlines() if '=' in x)
 if q.returncode or d.get('ActiveState')!='active' or not d.get('MainPID','').isdigit() or int(d['MainPID'])<=1:raise Stop('process_unavailable')
 return d

def readable(runner=run):
 q=runner(['runuser','-u','prometheus','--','/opt/promtool','check','config','/etc/prometheus/prometheus.yml'])
 if q.returncode:raise Stop('native_config_or_readability_failed')

def protect(profile,checkpoint,apply=False):
 desired=plan(profile);before=snapshot(desired);proc=process();readable();changes=[x for x,y in zip(desired,before) if any(x[k]!=y[k] for k in ['uid','gid','mode'])]
 if not apply:return {'state':'needs_hardening' if changes else 'protected','changes_required':len(changes),'process_active':True,'configuration_valid_readable':True,'applied':False}
 cp=pathlib.Path(checkpoint)
 if not cp.is_absolute() or cp.exists() or not cp.parent.is_dir():raise Stop('checkpoint_must_be_new')
 ps=cp.parent.lstat()
 if not stat.S_ISDIR(ps.st_mode) or ps.st_uid!=0 or ps.st_mode&0o022:raise Stop('unsafe_checkpoint_parent')
 cp.mkdir(mode=0o700);p=cp/'metadata-before.json';p.write_text(json.dumps({'paths':before,'process':proc},indent=2));p.chmod(0o600);changed=[]
 try:
  for wanted,old in zip(desired,before):
   if all(wanted[k]==old[k] for k in ['uid','gid','mode']):continue
   flags=os.O_RDONLY|os.O_NOFOLLOW|(os.O_DIRECTORY if wanted['path'] in DIRS else os.O_NONBLOCK);fd=os.open(wanted['path'],flags)
   try:
    s=os.fstat(fd)
    if (s.st_dev,s.st_ino)!=(old['dev'],old['ino']):raise Stop('inode_changed')
    changed.append(old);os.fchown(fd,0,0);os.fchmod(fd,wanted['mode'])
   finally:os.close(fd)
  after=snapshot(desired)
  if any(any(x[k]!=y[k] for k in ['uid','gid','mode']) for x,y in zip(desired,after)):raise Stop('protection_not_applied')
  readable()
  if process()!=proc:raise Stop('process_changed_during_work')
  out={'state':'protected','applied':True,'metadata_paths_changed':len(changed),'content_files_unchanged':len(FILES),'directories_root_owned':len(DIRS),'process_unchanged':True,'configuration_valid_readable':True,'service_actions_submitted':0,'baseline_changed':False,'observed_at':time.time()}
  p=cp/'result.json';p.write_text(json.dumps(out,indent=2));p.chmod(0o600);return out
 except Exception:
  for old in reversed(changed):
   p=pathlib.Path(old['path']);s=p.lstat()
   if (s.st_dev,s.st_ino)!=(old['dev'],old['ino']):raise Stop('rollback_inode_changed') from None
   os.chown(p,old['uid'],old['gid'],follow_symlinks=False);os.chmod(p,old['mode'],follow_symlinks=False)
  raise Stop('postcheck_failed_metadata_rolled_back') from None

def main():
 p=argparse.ArgumentParser();p.add_argument('--profile',required=True);p.add_argument('--apply',action='store_true');p.add_argument('--checkpoint');a=p.parse_args()
 try:
  s=os.lstat(a.profile)
  if not stat.S_ISREG(s.st_mode) or s.st_uid!=0 or s.st_mode&0o077:raise Stop('unsafe_profile')
  out=protect(json.loads(pathlib.Path(a.profile).read_text()),a.checkpoint,a.apply);print(json.dumps(out));return 0
 except Exception as e:print(json.dumps({'state':'stopped','reason':str(e) if isinstance(e,Stop) else 'native_check_unavailable'}));return 2
if __name__=='__main__':raise SystemExit(main())
