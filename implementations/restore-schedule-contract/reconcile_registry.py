#!/usr/bin/python3
"""Reconcile only the known superseded Forge restore-observation requirement."""
import argparse,copy,fcntl,hashlib,json,os,pathlib,re,stat,tempfile,time
CONFIG=pathlib.Path('/etc/daemon/autonomy-targets.json')
ROOT=pathlib.Path('/var/lib/daemon/autonomy')
BACKUPS=pathlib.Path('/var/backups/daemon')
TARGET='FORGE-01'
RETIRED='daemon-restore-verification.timer'
CURRENT=('daemon-enterprise-restore.timer','daemon-enterprise-restore-guard.timer')

def plan(value):
 if not isinstance(value,list) or not 1<=len(value)<=64:raise ValueError('Invalid target registry')
 if not all(isinstance(x,dict) and isinstance(x.get('name'),str) for x in value) or len({x['name'] for x in value})!=len(value):raise ValueError('Invalid target identities')
 matches=[x for x in value if x['name']==TARGET]
 if len(matches)!=1:raise ValueError('Exact existing Forge target required')
 old=matches[0].get('timers')
 if not isinstance(old,list) or not old or len(old)>512 or len(set(old))!=len(old) or not all(isinstance(x,str) and re.fullmatch(r'[A-Za-z0-9_.@:-]+\.timer',x) for x in old):raise ValueError('Invalid timer requirements')
 if RETIRED not in old:
  if not set(CURRENT)<=set(old):raise ValueError('Unknown registry transition; review before editing')
  return copy.deepcopy(value),False
 result=copy.deepcopy(value);target=next(x for x in result if x['name']==TARGET);target['timers']=sorted((set(old)-{RETIRED})|set(CURRENT))
 return result,True

def digest(raw):return hashlib.sha256(raw).hexdigest()
def protected(path):
 info=path.lstat()
 if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or info.st_mode&0o077 or info.st_size>1048576:raise ValueError('Protected regular input required')
 return info

def main(argv=None):
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--expected-current-sha256',required=True);parser.add_argument('--rollback',type=pathlib.Path);args=parser.parse_args(argv)
 if os.geteuid()!=0:raise PermissionError('Root required')
 if not re.fullmatch(r'[0-9a-f]{64}',args.expected_current_sha256):raise ValueError('Exact reviewed digest required')
 if ROOT.is_symlink() or ROOT.stat().st_uid!=0 or ROOT.stat().st_mode&0o022:raise ValueError('Unsafe existing lock directory')
 with (ROOT/'registry-contract.lock').open('a') as lock:
  os.chmod(lock.name,0o600);fcntl.flock(lock,fcntl.LOCK_EX);info=protected(CONFIG);raw=CONFIG.read_bytes()
  if digest(raw)!=args.expected_current_sha256:raise ValueError('Registry changed; no write')
  if args.rollback:
   path=args.rollback
   if path.parent!=BACKUPS or not path.name.startswith('autonomy-restore-contract-') or path.is_symlink():raise ValueError('Owned checkpoint required')
   protected(path);replacement=path.read_bytes();json.loads(replacement);changed=replacement!=raw
  else:
   result,changed=plan(json.loads(raw));replacement=(json.dumps(result,indent=2)+'\n').encode()
  if not changed:print(json.dumps({'already_current':True,'changed':False,'registry_sha256':digest(raw)}));return
  if BACKUPS.is_symlink() or BACKUPS.stat().st_uid!=0 or BACKUPS.stat().st_mode&0o022:raise ValueError('Unsafe existing checkpoint directory')
  checkpoint=BACKUPS/('autonomy-restore-contract-'+str(time.time_ns())+'.json');fd=os.open(checkpoint,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
  with os.fdopen(fd,'wb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
  fd,name=tempfile.mkstemp(prefix='.autonomy-contract-',dir=CONFIG.parent)
  try:
   os.fchmod(fd,info.st_mode&0o777);os.fchown(fd,info.st_uid,info.st_gid)
   with os.fdopen(fd,'wb') as stream:stream.write(replacement);stream.flush();os.fsync(stream.fileno())
   now=protected(CONFIG)
   if (now.st_ino,now.st_dev)!=(info.st_ino,info.st_dev) or digest(CONFIG.read_bytes())!=args.expected_current_sha256:raise ValueError('Concurrent registry change; checkpoint retained without overwrite')
   os.replace(name,CONFIG);directory=os.open(CONFIG.parent,os.O_RDONLY|os.O_DIRECTORY)
   try:os.fsync(directory)
   finally:os.close(directory)
  finally:
   if os.path.exists(name):os.unlink(name)
  print(json.dumps({'changed':True,'registry_sha256':digest(replacement),'previous_sha256':digest(raw),'checkpoint':checkpoint.name,'rollback':bool(args.rollback),'native_units_changed':False,'restore_started':False,'observation_refresh_required':True}))
if __name__=='__main__':main()
