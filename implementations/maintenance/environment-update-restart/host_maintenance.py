#!/usr/bin/python3
"""One approved graceful Forge restart; native boot verification runs independently."""
import fcntl,json,os,pathlib,shlex,subprocess,sys,time,ssl,urllib.request
BASE=pathlib.Path('/var/lib/daemon/environment-update-restart-20261102/host')
PLAN=BASE/'plan.json'
STATUS=BASE/'current.json'
VERIFY_PHASES={'HOST_REBOOT_REQUESTED','WAITING_FOR_BOOT_ACCEPTANCE'}
STOP_ORDER=[541,532,531,529,100,525,522,521,501,523,540]
START_ORDER=[540,501,523,521,522,525,100,529,531,532,541]
def command(args,timeout=45):
 p=subprocess.run(args,capture_output=True,text=True,timeout=timeout)
 if p.returncode:raise RuntimeError('native_command_failed:'+args[0])
 return p.stdout.strip()
def atomic(path,value):
 tmp=path.with_suffix('.pending');tmp.write_text(json.dumps(value,indent=2));tmp.chmod(0o600);tmp.replace(path)
def save(phase,**values):
 old=json.loads(STATUS.read_text()) if STATUS.exists() else {}
 if old and old.get('phase')!=phase:
  history=BASE/'history.jsonl'
  with history.open('a') as stream:history.chmod(0o600);stream.write(json.dumps(old)+'\n');stream.flush();os.fsync(stream.fileno())
  for key in ['error_type','restore_failures','acceptance','installations_remain_held','installations_require_review','new_boot_detected','rebuild_acceptance']:old.pop(key,None)
 old.update(phase=phase,observed_at=time.time(),**values);atomic(STATUS,old)
def boot():return pathlib.Path('/proc/sys/kernel/random/boot_id').read_text().strip()
def inventory():
 rows=json.loads(command(['pvesh','get','/nodes/forge-01/qemu','--output-format','json']))
 for row in rows:row.setdefault('node','forge-01')
 return rows
def running():return {int(r['vmid']) for r in inventory() if r.get('node')=='forge-01' and r.get('status')=='running'}
def native_properties(unit):return dict(x.split('=',1) for x in command(['systemctl','show',unit,'-p','ActiveState','-p','Result']).splitlines() if '=' in x)
def ctrl(code,payload=None,timeout=150):
 cfg=json.loads(PLAN.read_text());p=subprocess.run(['ssh','-F','/dev/null','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','IdentitiesOnly=yes','-o','ConnectTimeout=8','-i','/var/lib/daemon/ctrl-management/id_ed25519','root@'+cfg['controller'],'python3 -c '+shlex.quote(code)],input=json.dumps(payload or {}),capture_output=True,text=True,timeout=timeout)
 if p.returncode:raise RuntimeError('controller_operation_failed')
 return json.loads(p.stdout)
HOLD=r'''
import hashlib,json,os,pathlib,stat,subprocess,sys,time
v=json.load(sys.stdin);root=pathlib.Path('/var/lib/daemon/environment-update-restart-20261102/host');root.mkdir(mode=0o700,parents=True,exist_ok=True);record=root/'policy-hold.json';p=pathlib.Path('/etc/daemon/internet-update-policy.json');raw=p.read_bytes();d=json.loads(raw)
if v['action']=='hold' and record.exists():
 r=json.loads(record.read_text());assert d.get('maintenance_hold') is True and hashlib.sha256(raw).hexdigest()==r['held_sha256'],'Existing hold has changed'
 if r.get('initial_denial_verified') is True:
  print(json.dumps({'policy_action':'hold','maintenance_hold':True,'existing_owned_hold_verified':True,'observed_at':time.time()}));raise SystemExit(0)
elif v['action']=='hold':
 before=d.get('maintenance_hold',True);d['maintenance_hold']=True
 st=p.stat();tmp=p.with_suffix('.maintenance-pending');tmp.write_text(json.dumps(d,indent=2));tmp.chmod(stat.S_IMODE(st.st_mode));os.chown(tmp,st.st_uid,st.st_gid);tmp.replace(p)
 record.write_text(json.dumps({'before':before,'held_sha256':hashlib.sha256(p.read_bytes()).hexdigest()}));record.chmod(0o600)
elif record.exists():
 r=json.loads(record.read_text());assert hashlib.sha256(raw).hexdigest()==r['held_sha256'],'Policy changed during maintenance';d['maintenance_hold']=r['before'];st=p.stat();tmp=p.with_suffix('.maintenance-pending');tmp.write_text(json.dumps(d,indent=2));tmp.chmod(stat.S_IMODE(st.st_mode));os.chown(tmp,st.st_uid,st.st_gid);tmp.replace(p);r['released_sha256']=hashlib.sha256(p.read_bytes()).hexdigest();record.write_text(json.dumps(r));record.chmod(0o600);record.rename(root/'policy-hold.restored.json')
else:
 r=json.loads((root/'policy-hold.restored.json').read_text());assert hashlib.sha256(raw).hexdigest()==r['released_sha256'] and d.get('maintenance_hold') is r['before'],'Restored policy changed'
subprocess.run(['systemctl','start','daemon-internet-update-control.service'],check=True,capture_output=True,timeout=130)
u=json.loads(pathlib.Path('/opt/daemon/state/phoenix/internet-updates-current.json').read_text())
def confirmed_denial(h):
 if h.get('permit') is False:return True
 if h.get('permit') is not None or h.get('state')!='unavailable' or h.get('name')!='Media Download':return False
 proof=root.parent/'unavailable-guard.json';st=proof.lstat();assert proof.is_file() and not proof.is_symlink() and st.st_uid==0 and st.st_mode&0o777==0o600 and st.st_size<8192
 e=json.loads(proof.read_text());return e.get('name')==h['name'] and e.get('guard_denies') is True and e.get('transaction_idle') is True and 0<=time.time()-e.get('observed_at',0)<=600
assert v['action']!='hold' or u['maintenance_hold'] is True and all(confirmed_denial(h) for h in u['hosts'])
if v['action']=='hold':
 r=json.loads(record.read_text());r['initial_denial_verified']=True;tmp=record.with_suffix('.pending');tmp.write_text(json.dumps(r));tmp.chmod(0o600);tmp.replace(record)
print(json.dumps({'policy_action':v['action'],'maintenance_hold':u['maintenance_hold'],'observed_at':time.time()}))
'''
ACCEPT=r'''
import concurrent.futures,json,os,pathlib,runpy,ssl,subprocess,time,urllib.request,sys
v=json.load(sys.stdin)
boot_at=time.time()-float(pathlib.Path('/proc/uptime').read_text().split()[0])
a=json.loads(pathlib.Path('/opt/daemon/state/phoenix/automation-current.json').read_text());assert a.get('available') is True and 0<=time.time()-float(a['observed_at'])<=180 and a['workflow_issue_count']==0 and a['unavailable_hosts']==0 and a['observed_at']>boot_at and len(a.get('hosts',[]))>=12,'Workflow not ready'
ctx=ssl.create_default_context(cafile='/etc/daemon/pki/phoenix/root-ca.crt')
with urllib.request.urlopen('https://phoenix.daemon.home.arpa:9400/api/v1/session',context=ctx,timeout=10) as response:d=json.load(response)
assert response.status==200 and type(d.get('authenticated')) is bool
ns=runpy.run_path('/usr/local/sbin/daemon-autonomy-observer',run_name='postboot_kernel_acceptance');targets={x['name']:x for x in json.loads(pathlib.Path('/etc/daemon/autonomy-targets.json').read_text())};required={'PLEX-01':['plexmediaserver.service'],'MEDIA-OPS-01':['seerr.service','sonarr.service','radarr.service','prowlarr.service'],'MEDIA-DOWNLOAD-01':['daemon-sabnzbd.service']};results={}
for name,units in required.items():
 code="import json,os,subprocess,time;units="+repr(units)+";print(json.dumps({'available':True,'observed_at':time.time(),'state':'healthy','issues':[],'kernel':os.uname().release,'services_active':all(subprocess.run(['systemctl','is-active','--quiet',n],capture_output=True).returncode==0 for n in units)}))"
 r=ns['collect'](targets[name],code);assert r.get('available') and r.get('kernel')==v['media_kernels'][name] and r.get('services_active'),name+' acceptance pending';results[name]={'kernel':r['kernel'],'services_active':True}
f=json.loads(pathlib.Path('/var/lib/phoenix-functional/current.json').read_text());assert f['observed_at']>boot_at and f['state']=='healthy' and len(f['checks'])==39 and all(x['state']=='pass' for x in f['checks']),'Functional native cycle pending'
g=json.loads(pathlib.Path('/opt/daemon/state/phoenix/coverage-freshness-current.json').read_text());assert g['observed_at']>boot_at and g['state']=='healthy','Guardian native cycle pending'
print(json.dumps({'functional_checks':len(f['checks']),'observed_at':time.time(),'phoenix_verified_tls':True,'workflow_healthy':True,'media':results,'security_findings_retained':a['security_finding_count']}))
'''
RESUME_CTRL=r'''import json,pathlib,subprocess,time
p=pathlib.Path("/var/lib/daemon/environment-update-restart-20261102/schedules.json")
if p.exists():
 d=json.loads(p.read_text());units=d["units"]
 if units:subprocess.run(["systemctl","start",*units],check=True,capture_output=True,timeout=60)
 d["resumed_at"]=time.time();p.write_text(json.dumps(d));p.chmod(0o600)
print(json.dumps({"resumed":True}))'''
POST_RECORD="import runpy;runpy.run_path('/usr/local/libexec/record_environment_maintenance_20261102.py',run_name='__main__')"
def publish_result(state,**values):
 try:
  result=ctrl(POST_RECORD,{"state":state,"observed_at":time.time(),"completion":False,"scope":"Native infrastructure and bounded service acceptance; Git reconstruction acceptance remains pending.",**values},90)
  return result.get('published') is True and result.get('task_records_updated') is True
 except Exception:return False

def restart():
 cfg=json.loads(PLAN.read_text());assert cfg['boot_id']==boot();assert os.uname().release==cfg['running_kernel'];prequiesced=set(cfg.get('prequiesced_vmids',[]));assert prequiesced<=set(STOP_ORDER);assert running()==set(STOP_ORDER)-prequiesced
 for vm in prequiesced:assert command(['qm','status',str(vm)])=='status: stopped'
 assert not json.loads(command(['pvenode','task','list','--source','active','--output-format','json'])),'Active hypervisor task'
 save('HOLDING_INSTALLATIONS',stopped=[]);held=False;stopped=[];paused=[]
 try:
  held=True;ctrl(HOLD,{'action':'hold'},180)
  for unit in ['pvescheduler.service','daemon-media-boot-recovery.timer']:
   if native_properties(unit)['ActiveState']=='active':command(['systemctl','stop',unit]);paused.append(unit)
  if native_properties('daemon-caladan-replica.service')['ActiveState'] in ['active','activating']:command(['systemctl','stop','daemon-caladan-replica.service'],60)
  assert not json.loads(command(['pvenode','task','list','--source','active','--output-format','json']))
  save('GRACEFUL_GUEST_SHUTDOWN',paused_units=paused,stopped=stopped)
  for vm in STOP_ORDER:
   if vm in prequiesced:
    stopped.append(vm);save('GRACEFUL_GUEST_SHUTDOWN',stopped=stopped);continue
   command(['qm','shutdown',str(vm),'--timeout','240','--forceStop','0'],260)
   assert command(['qm','status',str(vm)])=='status: stopped','Guest did not shut down cleanly';stopped.append(vm);save('GRACEFUL_GUEST_SHUTDOWN',stopped=stopped)
  assert not running();save('HOST_REBOOT_REQUESTED',stopped=stopped);command(['systemctl','reboot'],15)
 except Exception as error:
  save('ABORT_RESTORING_GUESTS',error_type=type(error).__name__,stopped=stopped)
  failures=[]
  for vm in START_ORDER:
   try:
    if command(['qm','status',str(vm)])=='status: stopped':command(['qm','start',str(vm)],150)
   except Exception:failures.append(vm)
  for unit in paused:
   try:command(['systemctl','start',unit])
   except Exception:pass
  try:command(['systemctl','start','--no-block','daemon-caladan-replica.service'])
  except Exception:pass
  save('ABORTED',restore_failures=failures,installations_remain_held=held);publish_result('RESTART_ABORTED',restore_failure_count=len(failures),installations_remain_held=held);raise

def verify():
 if not STATUS.exists() or not PLAN.exists():return
 state=json.loads(STATUS.read_text());cfg=json.loads(PLAN.read_text())
 if state.get('phase') not in VERIFY_PHASES or boot()==cfg['boot_id']:return
 save('WAITING_FOR_BOOT_ACCEPTANCE',new_boot_detected=True)
 proof=cfg.get('infrastructure_boot_proof')
 if proof is not None:
  if not (set(proof)=={'cerberus','relayx','arrakis','caladan'} and all(x is True for x in proof.values()) and 0<=time.time()-cfg['infrastructure_proof_at']<=7200):
   save('BOOT_ACCEPTANCE_FAILED',error_type='infrastructure_boot_proof_invalid',installations_remain_held=True);publish_result('BOOT_ACCEPTANCE_FAILED',installations_remain_held=True);raise RuntimeError('Infrastructure boot proof invalid')
 if os.uname().release!=cfg['required_kernel']:
  save('BOOT_ACCEPTANCE_FAILED',error_type='unexpected_host_kernel',installations_remain_held=True);publish_result('BOOT_ACCEPTANCE_FAILED',installations_remain_held=True);raise RuntimeError('Unexpected host kernel')
 deadline=time.monotonic()+1000;accepted=None;last_error=None
 while time.monotonic()<deadline:
  try:
   assert running()==set(STOP_ORDER),'Guest startup pending'
   if proof is not None:
    cp=json.loads(pathlib.Path('/var/lib/daemon/environment-update-restart-20261102/consumers.json').read_text())
    for mount in cp['mounts']:assert command(['findmnt','-rn','-M',mount['target'],'-t',mount['type'],'-o','SOURCE'])==mount['source'],'Required network mount not restored'
    for path in ['/mnt/daemon-plex-media','/mnt/daemon-media-import','/mnt/daemon-media-staging']:assert command(['findmnt','-rn','-M',path,'-t','cifs,ext4','-o','FSTYPE']),'Media mount unavailable'
   accepted=ctrl(ACCEPT,{'media_kernels':cfg['media_kernels']},timeout=240);break
  except Exception as error:last_error=type(error).__name__;time.sleep(15)
 if not accepted:save('BOOT_ACCEPTANCE_FAILED',error_type=last_error,installations_remain_held=True);publish_result('BOOT_ACCEPTANCE_FAILED',installations_remain_held=True);raise RuntimeError('Boot acceptance deadline')
 released=False
 for attempt in range(4):
  try:ctrl(HOLD,{'action':'release'},180);released=True;break
  except Exception:time.sleep(10)
 if not released:
  save('BOOT_ACCEPTANCE_FAILED',error_type='policy_release_failed',installations_require_review=True);publish_result('BOOT_ACCEPTANCE_FAILED',installations_require_review=True);raise RuntimeError('Policy restoration failed')
 ctrl(RESUME_CTRL,timeout=90)
 for unit in cfg['resume_units']:
  command(['systemctl','start','--no-block',unit])
 save('ACTIVATED_AND_VERIFIED',host_kernel=os.uname().release,guest_count=len(running()),acceptance=accepted,rebuild_acceptance='Pending complete Git reconstruction; overall work remains in progress')
 published=publish_result('PASS_BOUNDED_SERVICE_ACCEPTANCE',host_kernel=os.uname().release,guest_count=len(running()),infrastructure_boots_verified=proof is not None,installations_policy_restored=True)
 current=json.loads(STATUS.read_text());current['phoenix_records_verified']=published;atomic(STATUS,current)

if __name__=='__main__':
 os.umask(0o077);assert os.geteuid()==0;BASE.mkdir(mode=0o700,parents=True,exist_ok=True)
 with (BASE/'operation.lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  if sys.argv[1]=='restart':restart()
  elif sys.argv[1]=='verify':verify()
  else:raise SystemExit('Unknown fixed operation')
