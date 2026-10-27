"""Authorized one-shot staged reboot. No force stops, updates, or permission bypass."""
import importlib.util,json,pathlib,sys,time,os,subprocess
ROOT=pathlib.Path('/home/operator/daemon-ops');sys.path.insert(0,str(ROOT))
import tls_logging as t
sys.path.insert(0,str(ROOT/'relayx-onion'));import switch
spec=importlib.util.spec_from_file_location('nas_restart',ROOT/'environment-restart-20261020/restart_nas.py');nas=importlib.util.module_from_spec(spec);spec.loader.exec_module(nas)
t.HOSTS['forge02']=os.environ.get('DAEMON_FORGE02_MANAGEMENT_ADDRESS','')
B=pathlib.Path(__file__).parent;REMOTE='/var/lib/daemon/environment-restart-20261027'
for name in ['FORGE_PREP','FORGE_RESUME','LOG_PREP','LOG_RESUME']:
 setattr(nas,name,getattr(nas,name).replace('/var/lib/daemon/environment-restart-20261020',REMOTE))
nas.FORGE_PREP=nas.FORGE_PREP.replace("['qm','shutdown',str(vm),'--timeout','180']","['qm','shutdown',str(vm),'--timeout','180','--forceStop','0']")
EXPECTED={100,501,521,522,523,525,529,531,532,540,541}
STAGES=[]
START_AT=1793103300
LATEST_START=START_AT+300
def execution_window(now):
 return START_AT <= now <= LATEST_START
def save(stage,**data):
 out={'stage':stage,'observed_at':time.time(),**data};STAGES.append({'stage':stage,'observed_at':out['observed_at']});out['stages']=list(STAGES);p=B/'current.json';q=p.with_suffix('.tmp');q.write_text(json.dumps(out));q.chmod(0o600);q.replace(p)
 with (B/'events.jsonl').open('a') as f:f.write(json.dumps(out)+'\n');f.flush();os.fsync(f.fileno())
 print(json.dumps(out),flush=True)
 try:
  t.host('ctrl',r'''import pathlib,json,sys
v=json.load(sys.stdin);proof=pathlib.Path('/var/lib/daemon/environment-restart-20261027/coordinator-proof.json');proof.parent.mkdir(parents=True,exist_ok=True,mode=0o700);proof.write_text(json.dumps(v));proof.chmod(0o600);p=pathlib.Path('/opt/daemon/state/phoenix/environment-restart-current.json');q=p.with_suffix('.tmp');q.write_text(json.dumps({'state':v['stage'],'observed_at':v['observed_at'],'scope':'Full infrastructure staged reboot; completion requires independent post-boot acceptance.','reason':v.get('reason',''),'completion':v.get('completion',False)}));q.chmod(0o644);q.replace(p);print(json.dumps({'recorded':True}))''',out,timeout=20)
 except Exception:pass

def wait(check,seconds=900):
 end=time.monotonic()+seconds
 while time.monotonic()<end:
  try:
   result=check()
   if result:return result
  except Exception:pass
  time.sleep(10)
 raise RuntimeError('Readiness deadline exceeded')
def switch_rows(path):
 r=switch.rows(path);return r if isinstance(r,list) else [r]
def uptime_seconds(value):
 import re
 match=re.fullmatch(r'(?:(\d+)w)?(?:(\d+)d)?(\d{1,2}):(\d{2}):(\d{2})',value)
 if match:
  n=[int(x or 0) for x in match.groups()]
  if n[-2]>59 or n[-1]>59:raise ValueError('Invalid uptime')
  return sum(a*b for a,b in zip(n,[604800,86400,3600,60,1]))
 match=re.fullmatch(r'(?:(\d+)w)?(?:(\d+)d)?(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?',value)
 if not match or not value:raise ValueError('Invalid uptime')
 return sum(int(a or 0)*b for a,b in zip(match.groups(),[604800,86400,3600,60,1]))

def switch_permission():
 for x in switch_rows('/user group'):
  if x.get('name')=='daemon-ops':
   p=x.get('policy',[]);return 'reboot' in (p if isinstance(p,list) else p.split(','))
 return False
CLUSTER=r'''import subprocess,json,pathlib
run=lambda a:subprocess.check_output(a,text=True)
node=run(['hostname','-s']).strip();rows=json.loads(run(['pvesh','get','/cluster/resources','--type','vm','--output-format','json']))
status=run(['pvecm','status']);tasks=json.loads(run(['pvesh','get','/nodes/'+node+'/tasks','--source','active','--output-format','json']))
print(json.dumps({'boot_id':pathlib.Path('/proc/sys/kernel/random/boot_id').read_text().strip(),'running':[x['vmid'] for x in rows if x.get('status')=='running' and x.get('node')==node],'tasks_empty':not tasks,'quorate':'Quorate:          Yes' in status,'three_votes':'Total votes:      3' in status}))'''
def cluster(h):return t.host(h,CLUSTER,timeout=40)
def nas_health(name):return nas.nas(name,nas.HEALTH if name=='arrakis' else nas.CAL_HEALTH,timeout=50)
def healthy_nas(x):return x['pools_online'] and x['locked_count']==0 and not x['jobs']
CERB='''<?php exec('/sbin/sysctl -n kern.boottime',$b,$rc);exec('/usr/bin/pgrep -x opnsense-update',$u,$ur);exec('/usr/bin/pgrep -x unbound',$d,$dr);exec('/sbin/pfctl -si 2>/dev/null',$f,$fr);exec('/usr/bin/wg show interfaces 2>/dev/null',$w,$wr);$wc=count(preg_split('/\\s+/',trim(implode(' ',$w)),-1,PREG_SPLIT_NO_EMPTY));echo json_encode(['boot'=>implode('',$b),'wireguard_available'=>$wr===0,'wireguard_interfaces'=>$wc,'update_running'=>$ur===0,'dns_running'=>$dr===0,'filter_enabled'=>strpos(implode('',$f),'Status: Enabled')!==false]);?>'''
F2_PREP=nas.BASE.replace('/var/lib/daemon/environment-restart-20261020',REMOTE)+'''
assert not (B/'forge02.json').exists()
assert json.loads(run(['pvesh','get','/nodes/forge-02/tasks','--source','active','--output-format','json']))==[]
assert not [x for x in json.loads(run(['pvesh','get','/cluster/resources','--type','vm','--output-format','json'])) if x.get('node')=='forge-02' and x.get('status')=='running']
d={'units':{n:active(n) for n in ['pvestatd','pvescheduler']},'mounts':[]}
for line in pathlib.Path('/proc/mounts').read_text().splitlines():
 f=line.split()
 if f[2] in ('nfs','nfs4','cifs'):d['mounts'].append({'source':f[0],'target':f[1]})
(B/'forge02.json').write_text(json.dumps(d))
for n,a in d['units'].items():
 if a:run(['systemctl','stop',n])
for m in sorted(d['mounts'],key=lambda x:len(x['target']),reverse=True):run(['umount',m['target']],45)
print(json.dumps({'paused':True,'mount_count':len(d['mounts'])}))
'''
F2_RESUME=nas.BASE.replace('/var/lib/daemon/environment-restart-20261020',REMOTE)+'''
d=json.loads((B/'forge02.json').read_text())
for m in d['mounts']:
 if subprocess.run(['mountpoint','-q',m['target']]).returncode:run(['perl','-MPVE::Storage','-e','PVE::Storage::activate_storage(PVE::Storage::config(),$ARGV[0]);',m['target'].split('/')[-1]],90)
 assert run(['findmnt','-rn','-M',m['target'],'-o','SOURCE'])==m['source']
for n,a in d['units'].items():
 if a:run(['systemctl','start',n])
print(json.dumps({'restored':True}))
'''
UNLOCK_METADATA="""ds=call('pool.dataset.query');rows=call('datastore.query','storage.encrypteddataset',[],{'select':['name']});names={x['name'] for x in rows}
roots=[x for x in ds if x.get('encrypted') and x.get('encryption_root')==x['id']]
print(json.dumps({'automatic_unlock_ready':bool(roots) and all(x['id'] in names and str(x.get('key_format',{}).get('value','')).upper()!='PASSPHRASE' for x in roots)}))
"""
def unlock_ready(name):
 if name=='arrakis':
  code="import json\nfrom truenas_api_client import Client\nwith Client(log_py_exceptions=False) as c:\n def call(method,*args):return c.call(method,*args)\n"+'\n'.join(' '+line for line in UNLOCK_METADATA.splitlines())
 else:code=nas.a.PRE+UNLOCK_METADATA
 return nas.nas(name,code,timeout=65)['automatic_unlock_ready']

def preflight():
 assert t.HOSTS['forge02'],'Forge-02 management address missing'
 assert switch_permission(),'RelayX reboot permission missing'
 for h in ['forge','forge02']:
  v=cluster(h);assert v['quorate'] and v['three_votes'] and v['tasks_empty']
  assert set(v['running'])==(EXPECTED if h=='forge' else set())
  verified=t.host(h,r"""import subprocess,json,re
run=lambda a:subprocess.check_output(a,text=True)
node=run(['hostname','-s']).strip();rows=json.loads(run(['pvesh','get','/cluster/resources','--type','vm','--output-format','json']));ok=True
for x in rows:
 if x.get('node')!=node or x.get('status')!='running':continue
 c=json.loads(run(['pvesh','get','/nodes/'+node+'/qemu/'+str(x['vmid'])+'/config','--output-format','json']))
 ok=ok and c.get('onboot')==1 and not c.get('lock')
 for k,v in c.items():
  if re.fullmatch(r'(?:scsi|virtio|sata|ide|efidisk)[0-9]+',k):ok=ok and (str(v).startswith('local-lvm:') or str(v).startswith('none'))
  if re.fullmatch(r'virtiofs[0-9]+',k):ok=ok and x['vmid'] in (529,531,532)
print(json.dumps({'local_boot_unlocked_autostart':bool(ok)}))""",timeout=45)
  assert verified['local_boot_unlocked_autostart']
 for n in ['arrakis','caladan']:assert healthy_nas(nas_health(n)) and unlock_ready(n)
 c=t.cerberus(CERB);assert not c['update_running'] and c['dns_running'] and c['filter_enabled'] and c['wireguard_available'] and c['wireguard_interfaces']>0
 return True

QUIESCE={
 'forge':['daemon-critical-backup-replica.timer','daemon-media-backup-replica.timer','pve-daily-update.timer'],
 'forge02':['pve-daily-update.timer'],
 'ctrl':['daemon-event-journal-archive.timer','daemon-archive-lifecycle.timer','daemon-internet-update-control.timer','daemon-plex-backup.timer','daemon-media-backup.timer','daemon-arrakis-config-backup.timer','daemon-enterprise-update-cycle.timer','daemon-forge01-config-backup.timer','daemon-forge02-config-backup.timer','daemon-quorum01-config-backup.timer','daemon-threadfin-update.timer','daemon-hypervisor-updates.timer']}
def quiesce_schedules():
 for host,timers in QUIESCE.items():
  t.host(host,r"""import pathlib,subprocess,json,sys
v=json.load(sys.stdin);root=pathlib.Path('/var/lib/daemon/environment-restart-20261027');root.mkdir(mode=0o700,exist_ok=True);p=root/'schedules.json';assert not p.exists()
def state(unit):return subprocess.check_output(['systemctl','show',unit,'-p','ActiveState','--value'],text=True).strip()
services=[x.replace('.timer','.service') for x in v['timers']]
assert all(state(x) not in ['active','activating','reloading'] for x in services),'A maintenance worker is active'
active=[x for x in v['timers'] if state(x)=='active']
assert all(subprocess.check_output(['systemctl','is-enabled',x],text=True).strip()=='enabled' for x in active),'Paused timer would not return on boot'
p.write_text(json.dumps(active));p.chmod(0o600)
if active:subprocess.run(['systemctl','stop',*active],capture_output=True,check=True,timeout=45)
assert all(state(x) not in ['active','activating','reloading'] for x in services),'A maintenance worker raced quiescing'
print(json.dumps({'paused_schedules':len(active)}))""",{'timers':timers},timeout=60)
def restore_schedules():
 for host in QUIESCE:
  t.host(host,r"""import pathlib,subprocess,json
p=pathlib.Path('/var/lib/daemon/environment-restart-20261027/schedules.json');units=json.loads(p.read_text()) if p.exists() else []
if units:subprocess.run(['systemctl','start',*units],capture_output=True,check=True,timeout=45)
print(json.dumps({'restored_schedules':len(units)}))""",timeout=60)

def observe_handoff():
 # The operations VM normally stops here. If shutdown aborts before that,
 # observe the native worker and restore paused schedules instead of disappearing.
 end=time.monotonic()+3600
 while time.monotonic()<end:
  status=t.host('forge',"import pathlib,json;print(pathlib.Path('/var/lib/daemon/environment-restart-20261027/host-status.json').read_text())",timeout=30)
  if status.get('state')=='RESTART_ABORTED':raise RuntimeError('Native host restart aborted')
  time.sleep(15)
 raise RuntimeError('Native host handoff deadline exceeded')


def main():
 os.umask(0o077)
 if '--preflight' in sys.argv:preflight();print(json.dumps({'preflight':True}));return
 assert execution_window(time.time()),'Outside authorized execution window'
 assert not (B/'started').exists(),'One-shot already attempted'
 preflight();assert execution_window(time.time()),'Preflight exceeded execution window';(B/'started').write_text(str(time.time()));save('PREFLIGHT_PASS')
 paused=[]
 try:
  quiesce_schedules();save('MAINTENANCE_SCHEDULES_QUIESCED')
  paused.append('log');t.host('log',nas.LOG_PREP,timeout=200)
  paused.append('forge');t.host('forge',nas.FORGE_PREP,timeout=850)
  paused.append('forge02');t.host('forge02',F2_PREP,timeout=240)
  save('CONSUMERS_QUIESCED')
  before=t.cerberus(CERB);save('CERBERUS_REBOOT_REQUESTED')
  try:t.cerberus("<?php exec('/usr/local/sbin/configctl system reboot >/dev/null 2>&1',$o,$r);echo json_encode(['requested'=>$r===0]);?>")
  except Exception:pass
  def firewall_ready():
   x=t.cerberus(CERB);return x['boot']!=before['boot'] and x['dns_running'] and x['filter_enabled'] and x['wireguard_available'] and x['wireguard_interfaces']==before['wireguard_interfaces']
  wait(firewall_ready);save('CERBERUS_BOOT_VERIFIED')
  old=switch.call(':put [/system resource get uptime]');save('RELAYX_REBOOT_REQUESTED')
  try:switch.call(':execute {/system reboot}')
  except Exception:pass
  time.sleep(20)
  def switch_ready():
   value=switch.call(':put [/system resource get uptime]')
   # Native uptime string is retained locally. Require a new boot below ten minutes.
   seconds=uptime_seconds(value)
   return value!=old and 0<seconds<600 and cluster('forge')['three_votes']
  wait(switch_ready);save('RELAYX_BOOT_VERIFIED')
  for name in ['arrakis','caladan']:
   before=nas_health(name);assert healthy_nas(before);save(name.upper()+'_REBOOT_REQUESTED')
   if name=='arrakis':code="import json\nfrom truenas_api_client import Client\nwith Client(log_py_exceptions=False) as c:c.call('system.reboot','Authorized full environment boot verification',{'delay':10})\nprint(json.dumps({'requested':True}))"
   else:code=nas.a.PRE+"call('system.reboot','Authorized full environment boot verification',{'delay':10});print(json.dumps({'requested':True}))"
   nas.nas(name,code,timeout=60)
   def ready():
    x=nas_health(name);return x['boot_id']!=before['boot_id'] and x['pools_online'] and x['locked_count']==0
   wait(ready,1200);wait(lambda:cluster('forge')['three_votes']);save(name.upper()+'_BOOT_VERIFIED')
  t.host('forge02',F2_RESUME,timeout=300);paused.remove('forge02')
  t.host('forge',nas.FORGE_RESUME,timeout=600);paused.remove('forge')
  t.host('log',nas.LOG_RESUME,timeout=200);paused.remove('log');save('STORAGE_CONSUMERS_RESTORED')
  before=cluster('forge02');assert before['tasks_empty'] and before['three_votes'] and not before['running'];save('FORGE02_REBOOT_REQUESTED')
  t.host('forge02',"import subprocess,json;subprocess.run(['systemd-run','--unit=daemon-authorized-reboot-20261027','--on-active=5s','/usr/bin/systemctl','reboot'],capture_output=True,check=True);print(json.dumps({'scheduled':True}))",timeout=30)
  def f2_ready():
   x=cluster('forge02');return x['boot_id']!=before['boot_id'] and x['three_votes'] and x['quorate']
  wait(f2_ready,1200);save('FORGE02_BOOT_VERIFIED')
  assert cluster('forge')['three_votes'];save('FORGE01_FINAL_REBOOT_HANDOFF')
  t.host('forge',r'''import pathlib,json,subprocess,shutil,time
b=pathlib.Path('/var/lib/daemon/environment-restart-20261027');cp=pathlib.Path('/var/backups/daemon/full-restart-'+str(int(time.time())));cp.mkdir(mode=0o700)
for n in ['host-plan.json','host-status.json']:
 if (b/n).exists():shutil.copy2(b/n,cp/n)
p=b/'host-plan.json';v=json.loads(p.read_text());v['boot_id']=pathlib.Path('/proc/sys/kernel/random/boot_id').read_text().strip();p.write_text(json.dumps(v));p.chmod(0o600)
subprocess.run(['systemd-run','--unit=daemon-full-restart-final-20261027','--on-active=10s','--property=TimeoutStartSec=4000','/usr/bin/python3',str(b/'forge_restart.py'),'restart'],capture_output=True,check=True)
print(json.dumps({'scheduled':True,'post_boot_verifier':'daemon-full-environment-boot-verify-20261027.service'}))''',timeout=45)
  save('FINAL_HOST_REBOOT_SCHEDULED_APPLICATION_ACCEPTANCE_PENDING')
  observe_handoff()
 except Exception as e:
  save('STOP_REQUIRES_REVIEW',error_type=type(e).__name__,paused_consumers=paused,schedules_require_review=True)
  # Recover paused consumers only after proving both NAS systems and quorum are ready.
  restored=[]
  try:
   assert all(healthy_nas(nas_health(n)) for n in ['arrakis','caladan'])
   assert cluster('forge')['quorate'] and cluster('forge')['three_votes']
   for host in list(reversed(paused)):
    file={'forge':'forge.json','forge02':'forge02.json','log':'log.json'}[host]
    exists=t.host(host,"import pathlib,json;print(json.dumps({'exists':pathlib.Path("+repr(REMOTE+'/'+file)+").exists()}))",timeout=30)['exists']
    if exists:t.host(host,{'forge':nas.FORGE_RESUME,'forge02':F2_RESUME,'log':nas.LOG_RESUME}[host],timeout=600)
    paused.remove(host);restored.append(host)
   restore_schedules()
   save('REBOOT_ABORTED_CONSUMERS_RESTORED',error_type=type(e).__name__,restored=restored,completion=False)
  except Exception:
   save('STOP_REQUIRES_REVIEW',error_type=type(e).__name__,paused_consumers=paused,schedules_require_review=True,completion=False)
  raise SystemExit(1)
if __name__=='__main__':
 try:main()
 except Exception as e:save('PREFLIGHT_STOP',error_type=type(e).__name__,reason='RelayX reboot permission missing' if str(e)=='RelayX reboot permission missing' else 'Preflight failed; inspect protected local evidence',completion=False);raise SystemExit(1)
