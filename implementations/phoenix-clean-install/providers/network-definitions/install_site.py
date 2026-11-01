"""Install static Atlas metadata only; never changes a network or observation clock."""
import argparse,hashlib,json,os,pathlib,shutil,tempfile,time
from site_definition import validate
TARGET=pathlib.Path('/opt/daemon/state/phoenix/network-topology.json')
def install(value,target=TARGET,expected=None,checkpoint_root=pathlib.Path('/var/backups/daemon')):
 validate(value)
 if target.is_symlink():raise ValueError('Symlink target refused')
 exists=target.exists();old=target.read_bytes() if exists else None
 if exists and (not expected or hashlib.sha256(old).hexdigest()!=expected):raise ValueError('Expected installed definition checksum required')
 if not exists and expected:raise ValueError('Expected definition is missing')
 if not target.parent.is_dir():raise ValueError('Install accepted Phoenix base first')
 body=(json.dumps(value,indent=2)+'\n').encode();cp=checkpoint_root/('atlas-site-'+str(time.time_ns()));cp.mkdir(mode=0o700,parents=True)
 if exists:shutil.copy2(target,cp/'before.json');(cp/'before.json').chmod(0o600)
 st=target.stat() if exists else None;fd,name=tempfile.mkstemp(prefix='.atlas-site-',dir=target.parent)
 try:
  os.fchmod(fd,st.st_mode&0o777 if st else 0o644)
  if st:os.fchown(fd,st.st_uid,st.st_gid)
  with os.fdopen(fd,'wb') as f:f.write(body);f.flush();os.fsync(f.fileno())
  if target.is_symlink() or (exists and target.read_bytes()!=old) or (not exists and target.exists()):raise ValueError('Concurrent definition change')
  os.replace(name,target)
 finally:
  if os.path.exists(name):os.unlink(name)
 return {'installed':True,'sha256':hashlib.sha256(body).hexdigest(),'zones':len(value['zones']),'checkpoint':str(cp),'previous_definition_present':exists,'network_changes':False,'service_restart':False}
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=pathlib.Path,required=True);p.add_argument('--expected-current-sha256');p.add_argument('--check',action='store_true');a=p.parse_args()
 if os.geteuid()!=0:raise PermissionError('Requires controller root')
 if a.source.stat().st_size>256*1024:raise ValueError('Definition too large')
 d=validate(json.loads(a.source.read_text()))
 if a.check:
  installed=validate(json.loads(TARGET.read_text()))
  if installed!=d:raise ValueError('Installed definition differs')
  r={'checked':True,'zones':len(d['zones']),'sha256':hashlib.sha256(TARGET.read_bytes()).hexdigest(),'network_changes':False}
 else:r=install(d,expected=a.expected_current_sha256)
 print(json.dumps(r))
if __name__=='__main__':
 try:main()
 except Exception as e:print(json.dumps({'state':'STOP','error_type':type(e).__name__}));raise SystemExit(1)
