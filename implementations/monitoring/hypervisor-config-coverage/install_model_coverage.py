#!/usr/bin/python3
"""Upgrade only backup evidence bindings in the existing Phoenix model collector."""
import pathlib,json,sys,hashlib,os,time,tempfile
v=json.load(sys.stdin);p=pathlib.Path('/usr/local/sbin/daemon-phoenix-model');old=p.read_text();assert hashlib.sha256(old.encode()).hexdigest()==v['before_sha256'],'Review changed model source before upgrading';module=pathlib.Path('/usr/local/lib/daemon/hypervisor_backup_view.py');assert not module.exists()
changes=[("'forge02_backup':('forge02-backup-current.json',108000)","'forge01_backup':('forge01-backup-current.json',108000),'forge02_backup':('forge02-backup-current.json',108000)"),("'forge02_backup':'Forge-02 encrypted configuration backup'","'forge01_backup':'Forge-01 encrypted configuration backup','forge02_backup':'Forge-02 encrypted configuration backup'"),('def epoch(value):',"import sys\nsys.path.insert(0,'/usr/local/lib/daemon')\nfrom hypervisor_backup_view import backup_status\n\ndef epoch(value):")]
start=old.index(" backup=data.get('forge02_backup'");end=old.index(" proton=data.get(",start)
new=old[:start]+''' for role,host,label in [('forge01','forge','Forge-01'),('forge02','forge02','Forge-02')]:
  src=role+'_backup';backup=data.get(src,{})
  backup_state,backup_reason=backup_status(backup,valid[src])
  node('service:'+role+'-config-backup',label+' configuration backup','service','enterprise',backup_state,backup_reason,src,times[src])
  placement='Controller is a guest on Forge-01; this copy does not protect against loss of that hypervisor.' if role=='forge01' else 'Encrypted export to controller storage on Forge-01; separate decryption key. Actual system restore remains untested.'
  edge('host:'+host,'service:'+role+'-config-backup','configuration protection',placement)
'''+old[end:]
for a,b in changes:assert new.count(a)==1,'Model binding changed';new=new.replace(a,b,1)
compile(new,str(p),'exec');compile(v['module'],str(module),'exec');cp=pathlib.Path('/var/backups/daemon')/('config-coverage-model-'+str(time.time_ns()));cp.mkdir(parents=True,mode=0o700);(cp/'worker').write_bytes(p.read_bytes());(cp/'worker').chmod(0o600)
def write(path,body,mode):
 fd,n=tempfile.mkstemp(prefix='.'+path.name+'.',dir=path.parent)
 try:
  with os.fdopen(fd,'w') as f:os.fchmod(f.fileno(),mode);f.write(body);f.flush();os.fsync(f.fileno())
  os.replace(n,path);d=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
  try:os.fsync(d)
  finally:os.close(d)
 finally:
  if os.path.exists(n):os.unlink(n)
write(module,v['module'],0o750);write(p,new,p.stat().st_mode&0o777);print(json.dumps({'deployed':True,'checkpoint':str(cp),'model_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'view_module_sha256':hashlib.sha256(module.read_bytes()).hexdigest(),'sources':['forge01_backup','forge02_backup']}))
