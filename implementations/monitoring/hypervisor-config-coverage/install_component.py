#!/usr/bin/python3
"""Guarded input/validation upgrade; never runs a backup or changes unit state."""
import sys,json,pathlib,hashlib,subprocess,time,os,tempfile
v=json.load(sys.stdin);module=pathlib.Path('/usr/local/lib/daemon/config_archive_coverage.py');assert not module.exists(),'Review an existing shared helper before replacing it'
allowed={'/usr/local/sbin/daemon-forge01-config-export','/usr/local/sbin/daemon-forge01-config-backup','/usr/local/sbin/daemon-forge02-config-backup'};prepared={}
for name,item in v['workers'].items():
 assert name in allowed;p=pathlib.Path(name);source=p.read_text();assert hashlib.sha256(source.encode()).hexdigest()==item['before_sha256'],'Source revision changed'
 if name.endswith('-backup'):
  state=subprocess.check_output(['systemctl','show',p.name+'.service','-p','ActiveState','--value'],text=True).strip();assert state not in ['active','activating','deactivating'],'Wait for active backup before upgrading'
 if 'source' in item:new=item['source']
 else:
  new=source
  for old,replacement in item['replacements']:assert new.count(old)==1,'Patch location changed';new=new.replace(old,replacement,1)
 compile(new,name,'exec');prepared[name]=new
compile(v['module'],str(module),'exec');checkpoint=pathlib.Path('/var/backups/daemon')/('config-coverage-'+str(time.time_ns()));checkpoint.mkdir(mode=0o700,parents=True)
for name in prepared:
 p=pathlib.Path(name);q=checkpoint/p.name;q.write_bytes(p.read_bytes());q.chmod(0o600)
(checkpoint/'scope.json').write_text(json.dumps({'workers':list(prepared),'created_module':str(module),'new_module_previously_absent':True}));(checkpoint/'scope.json').chmod(0o600)
def write(p,body,mode):
 p.parent.mkdir(parents=True,exist_ok=True);fd,n=tempfile.mkstemp(prefix='.'+p.name+'.',dir=p.parent)
 try:
  with os.fdopen(fd,'w') as f:os.fchmod(f.fileno(),mode);f.write(body);f.flush();os.fsync(f.fileno())
  os.replace(n,p);fd=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY)
  try:os.fsync(fd)
  finally:os.close(fd)
 finally:
  if os.path.exists(n):os.unlink(n)
write(module,v['module'],0o750)
for name,body in prepared.items():p=pathlib.Path(name);write(p,body,p.stat().st_mode&0o777)
print(json.dumps({'deployed':True,'checkpoint':str(checkpoint),'module_sha256':hashlib.sha256(module.read_bytes()).hexdigest(),'workers':{n:hashlib.sha256(pathlib.Path(n).read_bytes()).hexdigest() for n in prepared},'backup_executed':False,'unit_states_changed':False}))
