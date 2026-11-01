"""Root CLI for the two explicitly reviewed observer source paths."""
import argparse,hashlib,json,os,pathlib,shutil,tempfile,time
TARGETS={'nas':'/home/truenas_admin/migration_status.py','controller':'/usr/local/sbin/daemon-caladan-network'}
def replace(source,target,expected):
 if target.is_symlink() or not target.is_file():raise ValueError('Expected a regular installed source')
 old=target.read_bytes();st=target.stat()
 if hashlib.sha256(old).hexdigest()!=expected:raise ValueError('Installed source drift; stop')
 compile(source,str(target),'exec');cp=target.parent/(target.name+'.native-progress-before-'+str(time.time_ns()));cp.mkdir(mode=0o700);backup=cp/'before.py';backup.write_bytes(old);backup.chmod(0o600)
 fd,name=tempfile.mkstemp(prefix='.native-progress-',dir=target.parent)
 try:
  os.fchmod(fd,st.st_mode&0o777);os.fchown(fd,st.st_uid,st.st_gid)
  with os.fdopen(fd,'wb') as f:f.write(source);f.flush();os.fsync(f.fileno())
  if target.is_symlink() or hashlib.sha256(target.read_bytes()).hexdigest()!=expected:raise ValueError('Concurrent source drift; stop')
  os.replace(name,target)
 finally:
  if os.path.exists(name):os.unlink(name)
 return {'state':'DEPLOYED','sha256':hashlib.sha256(source).hexdigest(),'checkpoint':str(cp),'owner_and_mode_preserved':True,'restart_performed':False}
def main():
 p=argparse.ArgumentParser();p.add_argument('--target',choices=TARGETS,required=True);p.add_argument('--source',type=pathlib.Path,required=True);p.add_argument('--expected-current-sha256',required=True);a=p.parse_args()
 if os.geteuid()!=0:raise PermissionError('Run in the target system root shell')
 print(json.dumps(replace(a.source.read_bytes(),pathlib.Path(TARGETS[a.target]),a.expected_current_sha256)))
if __name__=='__main__':
 try:main()
 except Exception as e:print(json.dumps({'state':'STOP','error_type':type(e).__name__}));raise SystemExit(1)
