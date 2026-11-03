"""Reviewed existing-Plex worker upgrade; no application restart or package transaction."""
import argparse,fcntl,hashlib,json,os,pathlib,shutil,stat,subprocess,tempfile,time
BEFORE='567ff60fd8febb7d20c13672789151e9b322fbd6e0ddce33b9b2099c1be7f44c'
AFTER='00eeea8f6c2328ea00eb16e3715f9f950481a7de259115a8ca978417eb8733e1'
def digest(b):return hashlib.sha256(b).hexdigest()
def run(*args):return subprocess.run(args,capture_output=True,text=True,check=True)
def atomic(path,data,st):
 fd,tmp=tempfile.mkstemp(prefix='.'+path.name+'-',dir=path.parent)
 try:
  with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
  os.chmod(tmp,stat.S_IMODE(st.st_mode));os.chown(tmp,st.st_uid,st.st_gid);os.replace(tmp,path)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--check',action='store_true');args=parser.parse_args();assert os.geteuid()==0,'Run on Plex as root'
 target=pathlib.Path('/usr/local/sbin/daemon-plex-stable-update');source=pathlib.Path(__file__).with_name('plex_update.py').read_bytes();assert digest(source)==AFTER,'Candidate differs from reviewed worker';compile(source,str(target),'exec');st=target.lstat();assert stat.S_ISREG(st.st_mode) and st.st_uid==0 and not st.st_mode&0o022,'Unsafe existing owner';before=target.read_bytes();assert digest(before) in [BEFORE,AFTER],'Unexpected existing worker; review successor'
 if args.check or before==source:print(json.dumps({'eligible':True,'installed':before==source,'changed':False}));return
 unit='daemon-plex-stable-update.service';timer='daemon-plex-stable-update.timer';root=pathlib.Path('/var/lib/daemon/plex-stable-update');assert root.is_dir(),'Missing existing worker state'
 with (root/'lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);assert run('systemctl','show',unit,'-p','ActiveState','--value').stdout.strip() in ['inactive','failed'],'Worker already running';active=subprocess.run(['systemctl','is-active','--quiet',timer],capture_output=True).returncode==0
  if active:run('systemctl','stop',timer)
  try:
   assert target.read_bytes()==before,'Concurrent source change';cp=pathlib.Path('/var/backups/daemon')/('plex-complete-scan-'+str(time.time_ns()));cp.mkdir(mode=0o700,parents=True);shutil.copy2(target,cp/'worker.before');atomic(target,source,st)
  except BaseException:
   if target.read_bytes()==source:atomic(target,before,st)
   raise
  finally:
   if active:run('systemctl','start',timer)
 print(json.dumps({'installed':True,'changed':True,'source_sha256':digest(target.read_bytes()),'application_restarted':False,'updater_main_executed':False}))
if __name__=='__main__':main()
