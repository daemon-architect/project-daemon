"""Upgrade the known certificate worker and reconcile loaded state without restarting applications."""
import argparse,fcntl,hashlib,json,os,pathlib,shutil,stat,subprocess,tempfile,time
BEFORE=('09e09157daff7bc197eb6a230e39da61042b267bd218f41c731eb442868b4ddd','dcea1ed2de74720a7e86fa5d4860e7a98a8cded8727b943db8710c6b63bdca27')
AFTER='61e82bb9428be498098cf51baff0c848df7ffc78591aea9f71e97c606b79558f'
ROOT=pathlib.Path('/var/lib/daemon/certificate-config-provenance-20261103')
WORKER=pathlib.Path('/usr/local/sbin/daemon-media-download-cert-reload')
CONFIG=pathlib.Path('/etc/daemon/media-cert-reload.json')
UNIT='daemon-media-download-cert-reload.service'
TIMER='daemon-media-download-cert-reload.timer'
TEMP=pathlib.Path('/run/systemd/system')/(UNIT+'.d')/'90-daemon-reconcile-loaded.conf'
CALENDAR=pathlib.Path('/etc/systemd/system')/(TIMER+'.d')/'95-certificate-calendar.conf'
DROPIN='[Service]\nExecStart=\nExecStart=/usr/bin/python3 /usr/local/sbin/daemon-media-download-cert-reload --reconcile-loaded\n'
SCHEDULE='[Timer]\nOnBootSec=\nOnUnitActiveSec=\nOnUnitInactiveSec=\nOnCalendar=\nOnCalendar=*-*-* *:00/15:00\nPersistent=true\nRandomizedDelaySec=20s\nAccuracySec=5s\n'
def digest(raw):return hashlib.sha256(raw).hexdigest()
def run(*a,timeout=30):return subprocess.run(a,capture_output=True,text=True,check=True,timeout=timeout)
def put(path,raw,mode):
 path.parent.mkdir(parents=True,exist_ok=True);fd,temp=tempfile.mkstemp(prefix='.'+path.name+'-',dir=path.parent)
 try:
  with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
  os.chmod(temp,mode);os.replace(temp,path)
 finally:
  if os.path.exists(temp):os.unlink(temp)
def applications(clients):return {u:run('systemctl','show',u,'-p','MainPID','-p','ActiveState','-p','ExecMainStartTimestampMonotonic').stdout.strip() for u in clients}
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--config-input',required=True,type=pathlib.Path);parser.add_argument('--check',action='store_true');parser.add_argument('--resume-paused',action='store_true');args=parser.parse_args()
 if os.geteuid()!=0:raise RuntimeError('Run on the downloader as root')
 source=pathlib.Path(__file__).with_name('certificate_reloader.py');candidate=source.read_bytes()
 if digest(candidate)!=AFTER:raise RuntimeError('Unreviewed candidate source')
 st=WORKER.lstat();old=WORKER.read_bytes()
 if not stat.S_ISREG(st.st_mode) or st.st_uid!=0 or st.st_mode&0o022 or digest(old) not in [*BEFORE,AFTER]:raise RuntimeError('Existing worker differs from the reviewed upgrade')
 st=args.config_input.lstat()
 if not stat.S_ISREG(st.st_mode) or st.st_uid!=0 or st.st_mode&0o077 or st.st_size>8192:raise RuntimeError('Protect the private input as root mode0600')
 config=json.loads(args.config_input.read_text())
 if set(config)!={'server_name','address'}:raise RuntimeError('Unexpected site schema')
 ns={'__name__':'installer_candidate'};exec(compile(candidate,str(source),'exec'),ns);backend=ns['Backend'](config);backend.record=lambda identity:False;before=applications(ns['CLIENTS']);result=ns['reconcile'](backend,True)
 if result['application_restarted'] or applications(ns['CLIENTS'])!=before:raise RuntimeError('Preflight altered a consumer')
 if args.check:print(json.dumps({'eligible':True,'already_installed':digest(old)==AFTER,'applications_unchanged':True,'changed':False}));return
 if digest(old)==AFTER:raise RuntimeError('Already installed; use --check and inspect existing receipt')
 if TEMP.exists():raise RuntimeError('Existing runtime override requires review')
 if CONFIG.exists():
  st=CONFIG.lstat()
  if not stat.S_ISREG(st.st_mode) or st.st_uid!=0 or st.st_mode&0o077 or json.loads(CONFIG.read_text())!=config:raise RuntimeError('Existing site configuration requires review')
 if CALENDAR.exists() and CALENDAR.read_text()!=SCHEDULE:raise RuntimeError('Existing calendar override differs')
 if run('systemctl','show',UNIT,'-p','ActiveState','--value').stdout.strip() not in ['inactive','failed']:raise RuntimeError('Reload worker is already running')
 timer_active=subprocess.run(['systemctl','is-active','--quiet',TIMER],capture_output=True).returncode==0
 if args.resume_paused:
  paused=json.loads((ROOT/'reload-timer-pause.json').read_text())
  if paused['timer']!=TIMER:raise RuntimeError('Pause receipt differs')
  timer_active=paused['before']['ActiveState']=='active'
 ROOT.mkdir(mode=0o700,parents=True,exist_ok=True)
 with (ROOT/'install.lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);run('systemctl','stop',TIMER)
  if run('systemctl','show',UNIT,'-p','ActiveState','--value').stdout.strip() not in ['inactive','failed']:raise RuntimeError('Worker activated concurrently; timer remains paused for review')
  cp=ROOT/('before-'+str(time.time_ns()));cp.mkdir(mode=0o700);shutil.copy2(WORKER,cp/'worker.before');state=ns['STATE']
  for existing in [CONFIG,CALENDAR]:
   if existing.exists():shutil.copy2(existing,cp/existing.name)
  if state.is_file():shutil.copy2(state,cp/'loaded-state.before');(cp/'loaded-state.before').chmod(0o600)
  put(CONFIG,(json.dumps(config,indent=2)+'\n').encode(),0o600);put(WORKER,candidate,0o700);put(TEMP,DROPIN.encode(),0o644);put(CALENDAR,SCHEDULE.encode(),0o644)
  try:
   run('systemctl','daemon-reload');run('systemctl','start',UNIT,timeout=45);props=dict(x.split('=',1) for x in run('systemctl','show',UNIT,'-p','Result','-p','ExecMainStatus').stdout.splitlines() if '=' in x)
   if props!={'Result':'success','ExecMainStatus':'0'}:raise RuntimeError('Native reconciliation failed')
   if applications(ns['CLIENTS'])!=before:raise RuntimeError('Application process identity changed')
  finally:
   if TEMP.is_file() and TEMP.read_text()==DROPIN:TEMP.unlink();run('systemctl','daemon-reload')
  if timer_active:run('systemctl','start',TIMER)
  out={'observed_at':time.time(),'state':'native_reconciliation_verified','worker_sha256':digest(WORKER.read_bytes()),'native_service_success':True,'applications_unchanged':True,'receipt_reconciled_without_restart':True,'temporary_no_restart_override_removed':not TEMP.exists(),'calendar_deadline_enabled':True,'timer_restored':subprocess.run(['systemctl','is-active','--quiet',TIMER],capture_output=True).returncode==0,'old_worker_retained':True};put(ROOT/'installation.json',(json.dumps(out,indent=2)+'\n').encode(),0o600);print(json.dumps(out))
if __name__=='__main__':main()
