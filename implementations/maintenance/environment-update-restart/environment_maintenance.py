#!/usr/bin/python3
"""One authorized staged restart; preserve guests and defer final host acceptance to Forge."""
import hashlib,json,os,pathlib,subprocess,sys,time,re
from transport import Transport,Switch,NativeNAS
B=pathlib.Path(__file__).parent
t=Transport(lambda:json.loads((B/'plan.json').read_text()))
switch=Switch(t);nas=NativeNAS(t)
REMOTE='/var/lib/daemon/environment-update-restart-20261102'
EXPECTED={100,501,521,522,523,525,529,531,532,540,541}
KEEP={523,540}
ORDER=[541,532,531,529,100,525,522,521,501]
CERB=r'''<?php exec('/sbin/sysctl -n kern.boottime',$b,$rc);exec('/usr/bin/pgrep -x opnsense-update',$u,$ur);exec('/usr/bin/pgrep -x unbound',$d,$dr);exec('/sbin/pfctl -si 2>/dev/null',$f,$fr);exec('/usr/bin/wg show interfaces 2>/dev/null',$w,$wr);$wc=count(preg_split('/\s+/',trim(implode(' ',$w)),-1,PREG_SPLIT_NO_EMPTY));exec('/usr/local/sbin/pkg query %v opnsense',$pv,$pr);exec("/usr/bin/pgrep -f '/usr/local/opnsense/scripts/firmware/(update|launcher)\\.sh'",$fu,$fur);echo json_encode(['package_version'=>implode('',$pv),'firmware_worker_active'=>$fur===0,'boot'=>implode('',$b),'wireguard_available'=>$wr===0,'wireguard_interfaces'=>$wc,'update_running'=>$ur===0,'dns_running'=>$dr===0,'filter_enabled'=>strpos(implode('',$f),'Status: Enabled')!==false]);?>'''
def atomic(path,value):
 tmp=path.with_suffix('.pending');tmp.write_text(json.dumps(value,indent=2));tmp.chmod(0o600);tmp.replace(path)
def execution_window(now,start):return start<=now<=start+300

def publish(value):
 try:
  t.host('ctrl',r'''import json,pathlib,sys,stat,os
v=json.load(sys.stdin);p=pathlib.Path('/opt/daemon/state/phoenix/environment-restart-current.json');st=p.stat() if p.exists() else None;q=p.with_suffix('.pending');q.write_text(json.dumps(v,indent=2));q.chmod(stat.S_IMODE(st.st_mode) if st else 0o644)
if st:os.chown(q,st.st_uid,st.st_gid)
q.replace(p);print(json.dumps({'published':True}))''',value,timeout=20)
 except Exception:pass

def save(stage,**values):
 previous=json.loads((B/'current.json').read_text()) if (B/'current.json').exists() else {}
 events=previous.get('stages',[])+[{'stage':stage,'observed_at':time.time()}]
 out={'stage':stage,'state':stage,'observed_at':time.time(),'completion':False,'stages':events,**values};atomic(B/'current.json',out)
 print(json.dumps({'stage':stage,'observed_at':out['observed_at'],'error_type':values.get('error_type')}),flush=True)
 publish({k:out[k] for k in ['state','observed_at','completion']}|{'scope':'One staged Enterprise infrastructure restart; native postboot acceptance required.'})
 return out

def wait(check,seconds=900):
 end=time.monotonic()+seconds
 while time.monotonic()<end:
  try:
   result=check()
   if result:return result
  except Exception:pass
  time.sleep(10)
 raise RuntimeError('readiness_deadline')

def uptime_seconds(value):
 import re
 m=re.fullmatch(r'(?:(\d+)w)?(?:(\d+)d)?(\d{1,2}):(\d{2}):(\d{2})',value)
 if m:
  vals=[int(x or 0) for x in m.groups()]
  if vals[-2]>59 or vals[-1]>59:raise ValueError('invalid_uptime')
  return sum(a*b for a,b in zip(vals,[604800,86400,3600,60,1]))
 m=re.fullmatch(r'(?:(\d+)w)?(?:(\d+)d)?(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?',value)
 if not m or not value:raise ValueError('invalid_uptime')
 return sum(int(a or 0)*b for a,b in zip(m.groups(),[604800,86400,3600,60,1]))

def switch_permission():
 rows=switch.rows('/user group')
 for row in rows:
  if row.get('name')=='daemon-ops':
   policies=row.get('policy',[]);return 'reboot' in (re.split(r'[,;]',policies) if isinstance(policies,str) else policies)
 return False

NAS_HEALTH=r'''import pathlib,json
from truenas_api_client import Client
with Client(log_py_exceptions=False) as c:
 def call(name,*args):return c.call(name,*args)
 BODY
'''
NAS_BODY="""pools=call('pool.query');ds=call('pool.dataset.query');registered={x['name'] for x in call('datastore.query','storage.encrypteddataset',[],{'select':['name']})};roots=[x for x in ds if x.get('encrypted') and x.get('encryption_root')==x['id']];jobs=call('core.get_jobs',[['state','in',['RUNNING','WAITING']]])
critical=[x['method'] for x in jobs if x['method'].startswith(('update.','pool.create','pool.export','pool.import','pool.replace','pool.dataset.change_key','pool.dataset.lock'))]
print(json.dumps({'boot_id':pathlib.Path('/proc/sys/kernel/random/boot_id').read_text().strip(),'pools_online':bool(pools) and all(x['status']=='ONLINE' for x in pools),'locked_count':sum(bool(x.get('locked')) for x in ds),'automatic_unlock_ready':bool(roots) and all(x['id'] in registered and str(x.get('key_format',{}).get('value','')).upper()!='PASSPHRASE' for x in roots),'critical_job_count':len(critical),'resilver_active':any(str((x.get('scan') or {}).get('function','')).upper()=='RESILVER' and str((x.get('scan') or {}).get('state','')).upper()=='SCANNING' for x in pools)}))"""
def nas_health(name):
 if name=='arrakis':code=NAS_HEALTH.replace(' BODY','\n'.join(' '+line for line in NAS_BODY.splitlines()))
 else:code=nas.a.PRE+'import pathlib\n'+NAS_BODY
 return nas.nas(name,code,timeout=65)
def healthy_nas(value):return value['pools_online'] and value['locked_count']==0 and value['automatic_unlock_ready'] and value['critical_job_count']==0 and not value['resilver_active']

PREFLIGHT=r'''import json,os,pathlib,subprocess,runpy,sys
v=json.load(sys.stdin);ns=runpy.run_path('/usr/local/sbin/daemon-environment-maintenance-20261102',run_name='read_only_maintenance');cfg=json.loads(ns['PLAN'].read_text());p=pathlib.Path('/usr/local/sbin/daemon-environment-maintenance-20261102');import hashlib
assert hashlib.sha256(p.read_bytes()).hexdigest()==v['kernel_source_sha256'],'native_source_drift'
rows=ns['inventory']();expected=set(v['expected_vmids']);assert ns['running']()==expected,'guest_inventory_changed'
assert not json.loads(ns['command'](['pvesh','get','/nodes/forge-01/lxc','--output-format','json'])) or not any(x.get('status')=='running' for x in json.loads(ns['command'](['pvesh','get','/nodes/forge-01/lxc','--output-format','json'])))
for vm in expected:
 conf=json.loads(ns['command'](['pvesh','get','/nodes/forge-01/qemu/'+str(vm)+'/config','--output-format','json']));assert conf.get('onboot')==1 and not conf.get('lock'),'boot_contract_changed'
assert pathlib.Path('/boot/vmlinuz-'+cfg['required_kernel']).is_file() and pathlib.Path('/boot/initrd.img-'+cfg['required_kernel']).is_file()
ns['command'](['grub-script-check','/boot/grub/grub.cfg']);assert not ns['command'](['dpkg','--audit'])
status={k.strip():v.strip() for line in ns['command'](['pvecm','status']).splitlines() if ':' in line for k,v in [line.split(':',1)]};assert status.get('Quorate')=='Yes' and status.get('Expected votes')=='1' and status.get('Total votes')=='1','quorum_contract_changed'
print(json.dumps({'ready':True,'running_guests':len(expected),'kernel':os.uname().release,'required_kernel':cfg['required_kernel'],'quorate':True,'expected_votes':1,'total_votes':1}))'''

QUIESCE=r'''import json,pathlib,runpy,subprocess,sys,time
v=json.load(sys.stdin);ns=runpy.run_path('/usr/local/sbin/daemon-environment-maintenance-20261102',run_name='quiesce');base=pathlib.Path('/var/lib/daemon/environment-update-restart-20261102');base.mkdir(mode=0o700,parents=True,exist_ok=True);cp=base/'consumers.json';assert not cp.exists(),'checkpoint_exists'
assert ns['running']()==set(v['expected_vmids']);assert not json.loads(ns['command'](['pvenode','task','list','--source','active','--output-format','json']))
ns['ctrl'](ns['HOLD'],{'action':'hold'},180)
units=['pvescheduler.service','pvestatd.service','daemon-media-boot-recovery.timer','daemon-critical-backup-replica.timer','daemon-media-backup-replica.timer','daemon-caladan-replica.timer']
d={'original_vmids':v['expected_vmids'],'stopped':[],'units':{u:ns['native_properties'](u)['ActiveState']=='active' for u in units},'mounts':[],'phase':'QUIESCING'}
for line in pathlib.Path('/proc/mounts').read_text().splitlines():
 f=line.split()
 if f[2] in ['cifs','nfs','nfs4']:d['mounts'].append({'source':f[0],'target':f[1],'type':f[2]})
ns['atomic'](cp,d)
for unit,active in d['units'].items():
 if active:ns['command'](['systemctl','stop',unit],60)
if ns['native_properties']('daemon-caladan-replica.service')['ActiveState'] in ['active','activating']:ns['command'](['systemctl','stop','daemon-caladan-replica.service'],90)
assert not json.loads(ns['command'](['pvenode','task','list','--source','active','--output-format','json']))
for vm in v['stop_order']:
 ns['command'](['qm','shutdown',str(vm),'--timeout','240','--forceStop','0'],260);assert ns['command'](['qm','status',str(vm)])=='status: stopped';d['stopped'].append(vm);ns['atomic'](cp,d)
assert ns['running']()=={523,540}
for mount in sorted(d['mounts'],key=lambda x:len(x['target']),reverse=True):
 for attempt in range(12):
  q=subprocess.run(['umount',mount['target']],capture_output=True,text=True,timeout=30)
  if q.returncode==0:break
  if 'busy' not in q.stderr.lower():raise RuntimeError('unmount_failed')
  time.sleep(5)
 else:raise RuntimeError('mount_busy')
d['phase']='QUIESCED';ns['atomic'](cp,d);print(json.dumps({'quiesced':True,'stopped_guests':len(d['stopped']),'unmounted_count':len(d['mounts'])}))'''

MOUNTS=r'''import json,pathlib,runpy,subprocess
ns=runpy.run_path('/usr/local/sbin/daemon-environment-maintenance-20261102',run_name='restore_mounts');cp=pathlib.Path('/var/lib/daemon/environment-update-restart-20261102/consumers.json');d=json.loads(cp.read_text())
for mount in sorted(d['mounts'],key=lambda x:len(x['target'])):
 if subprocess.run(['mountpoint','-q',mount['target']],capture_output=True).returncode:
  if mount['target'].startswith('/mnt/pve/'):ns['command'](['perl','-MPVE::Storage','-e','PVE::Storage::activate_storage(PVE::Storage::config(),$ARGV[0]);',mount['target'].split('/')[-1]],120)
  else:ns['command'](['mount',mount['target']],120)
 assert ns['command'](['findmnt','-rn','-M',mount['target'],'-t',mount['type'],'-o','SOURCE'])==mount['source'],'mount_source_mismatch'
if d['units'].get('pvestatd.service'):ns['command'](['systemctl','start','pvestatd.service'])
d['phase']='MOUNTS_RESTORED';ns['atomic'](cp,d);print(json.dumps({'mounts_verified':len(d['mounts'])}))'''

HANDOFF=r'''import json,pathlib,runpy,subprocess,sys,time,os
v=json.load(sys.stdin);ns=runpy.run_path('/usr/local/sbin/daemon-environment-maintenance-20261102',run_name='host_handoff');d=json.loads(pathlib.Path('/var/lib/daemon/environment-update-restart-20261102/consumers.json').read_text());assert d['phase']=='MOUNTS_RESTORED';assert ns['running']()=={523,540};assert set(d['stopped'])==set(v['expected_vmids'])-{523,540}
cfg=json.loads(ns['PLAN'].read_text());cfg.update(boot_id=ns['boot'](),running_kernel=os.uname().release,prequiesced_vmids=d['stopped'],infrastructure_boot_proof=v['proof'],infrastructure_proof_at=time.time(),resume_units=[u for u,active in d['units'].items() if active]+['daemon-caladan-replica.service']);ns['atomic'](ns['PLAN'],cfg)
ns['save']('SCHEDULED_FINAL_HANDOFF',guest_count=len(v['expected_vmids']),stopped=d['stopped'],installations_remain_held=True)
subprocess.run(['systemctl','reset-failed','daemon-environment-maintenance-20261102-restart.service'],capture_output=True,timeout=10)
p=subprocess.run(['systemd-run','--unit=daemon-environment-final-restart-20261102','--on-active=15s','--property=Type=oneshot','--property=TimeoutStartSec=20min','/usr/local/sbin/daemon-environment-maintenance-20261102','restart'],capture_output=True,text=True,timeout=20);assert p.returncode==0,'handoff_failed';print(json.dumps({'scheduled':True,'seconds':15,'native_verifier_enabled':subprocess.run(['systemctl','is-enabled','--quiet','daemon-environment-maintenance-20261102-verify.service']).returncode==0}))'''

ABORT=r'''import json,pathlib,runpy,subprocess
ns=runpy.run_path('/usr/local/sbin/daemon-environment-maintenance-20261102',run_name='abort_restore');p=pathlib.Path('/var/lib/daemon/environment-update-restart-20261102/consumers.json');failed=[]
if p.exists():
 d=json.loads(p.read_text())
 for vm in [501,523,521,522,525,100,529,531,532,540,541]:
  try:
   if vm in d['original_vmids'] and ns['command'](['qm','status',str(vm)])=='status: stopped':ns['command'](['qm','start',str(vm)],150)
  except Exception:failed.append(vm)
 for unit,active in d['units'].items():
  if active:
   try:ns['command'](['systemctl','start',unit],60)
   except Exception:failed.append(unit)
print(json.dumps({'restore_failure_count':len(failed),'installations_remain_held':True}))'''

CTRL_QUIESCE=r'''import json,pathlib,subprocess,time
root=pathlib.Path("/var/lib/daemon/environment-update-restart-20261102");root.mkdir(mode=0o700,parents=True,exist_ok=True);p=root/"schedules.json";assert not p.exists()
names=["daemon-event-journal-archive.timer","daemon-archive-lifecycle.timer","daemon-plex-backup.timer","daemon-media-backup.timer","daemon-arrakis-config-backup.timer","daemon-caladan-config-backup.timer","daemon-enterprise-update-cycle.timer","daemon-forge01-config-backup.timer","daemon-threadfin-update.timer","daemon-hypervisor-updates.timer"]
def state(unit):return subprocess.check_output(["systemctl","show",unit,"-p","ActiveState","--value"],text=True,timeout=10).strip()
assert not any(state(n.replace(".timer",".service")) in ["active","activating","reloading"] for n in names),"maintenance_worker_active"
active=[n for n in names if state(n)=="active"];p.write_text(json.dumps({"units":active,"created_at":time.time()}));p.chmod(0o600)
if active:subprocess.run(["systemctl","stop",*active],check=True,capture_output=True,timeout=40)
assert not any(state(n.replace(".timer",".service")) in ["active","activating","reloading"] for n in names),"maintenance_worker_raced"
print(json.dumps({"paused_schedules":len(active)}))'''
CTRL_RESUME=r'''import json,pathlib,subprocess,time
p=pathlib.Path("/var/lib/daemon/environment-update-restart-20261102/schedules.json")
if p.exists():
 d=json.loads(p.read_text());units=d["units"]
 if units:subprocess.run(["systemctl","start",*units],check=True,capture_output=True,timeout=60)
 d["resumed_at"]=time.time();p.write_text(json.dumps(d));p.chmod(0o600)
print(json.dumps({"resumed":True}))'''

def preflight(cfg):
 assert switch_permission(),'switch_reboot_permission'
 host=t.host('forge',PREFLIGHT,{'expected_vmids':sorted(EXPECTED),'kernel_source_sha256':cfg['kernel_source_sha256']},timeout=180)
 storage={name:nas_health(name) for name in ['arrakis','caladan']};assert all(healthy_nas(x) for x in storage.values()),'nas_readiness'
 firewall=t.cerberus(CERB);assert firewall['dns_running'] and firewall['filter_enabled'] and firewall['wireguard_available'] and not firewall['update_running'] and firewall['wireguard_interfaces']>0,'firewall_readiness'
 return {'host_ready':host['ready'],'nas_ready':{k:healthy_nas(v) for k,v in storage.items()},'firewall_ready':True,'switch_reboot_permission':True}

def main():
 os.umask(0o077);cfg=json.loads((B/'plan.json').read_text());assert cfg['coordinator_sha256']==hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest(),'coordinator_source_drift';assert cfg['transport_sha256']==hashlib.sha256(pathlib.Path(__file__).with_name('transport.py').read_bytes()).hexdigest(),'transport_source_drift'
 if '--preflight' in sys.argv:print(json.dumps(preflight(cfg)));return
 assert execution_window(time.time(),cfg['start_at']),'outside_execution_window';resume='--resume-pre-quiesce' in sys.argv
 if resume:
  assert (B/'started').exists() and not (B/'resumed-pre-quiesce').exists();prior=json.loads((B/'current.json').read_text());assert prior['stage']=='STOP_REQUIRES_REVIEW' and not any(x['stage']=='CONSUMERS_QUIESCED' for x in prior['stages'])
  evidence=t.host('forge',"import pathlib,json;print(json.dumps({'checkpoint_exists':pathlib.Path('/var/lib/daemon/environment-update-restart-20261102/consumers.json').exists()}))",timeout=30);assert evidence['checkpoint_exists'] is False
 else:assert not (B/'started').exists(),'one_shot_already_attempted'
 preflight(cfg);assert execution_window(time.time(),cfg['start_at']),'preflight_missed_window'
 if resume:(B/'resumed-pre-quiesce').write_text(str(time.time()))
 else:(B/'started').write_text(str(time.time()))
 save('PREFLIGHT_PASS');quiesced=False;proof={}
 try:
  if resume:
   confirmed=t.host('ctrl',"import pathlib,json,subprocess;d=json.loads(pathlib.Path('/var/lib/daemon/environment-update-restart-20261102/schedules.json').read_text());assert 'resumed_at' not in d;assert all(subprocess.check_output(['systemctl','show',n,'-p','ActiveState','--value'],text=True).strip()=='inactive' for n in d['units']);print(json.dumps({'paused':True}))",timeout=45);assert confirmed['paused']
  else:t.host('ctrl',CTRL_QUIESCE,timeout=180)
  save('MAINTENANCE_SCHEDULES_QUIESCED')
  quiesced=True;t.host('forge',QUIESCE,{'expected_vmids':sorted(EXPECTED),'stop_order':ORDER},timeout=2700);save('CONSUMERS_QUIESCED')
  before=t.cerberus(CERB)
  if cfg.get('firmware_update'):
   save('CERBERUS_STABLE_UPDATE_REQUESTED')
   result=t.cerberus("<?php if(!is_file('/conf/daemon-maintenance-20261102/config-before.xml')){echo json_encode(['requested'=>false]);exit;}exec('/usr/local/sbin/configctl firmware update',$o,$r);echo json_encode(['requested'=>$r===0]);?>")
   assert result['requested'],'firmware_request_failed'
   def updated_firewall():
    current=t.cerberus(CERB);return current['package_version']=='26.7.8_2' and not current['update_running'] and not current['firmware_worker_active']
   wait(updated_firewall,1800);save('CERBERUS_STABLE_UPDATE_INSTALLED')
  current=t.cerberus(CERB)
  save('CERBERUS_REBOOT_REQUESTED')
  try:
   if current['boot']==before['boot']:t.cerberus("<?php exec('/usr/local/sbin/configctl system reboot >/dev/null 2>&1',$o,$r);echo json_encode(['requested'=>$r===0]);?>")
  except Exception:pass
  def firewall_ready():
   current=t.cerberus(CERB);return current['boot']!=before['boot'] and current['dns_running'] and current['filter_enabled'] and current['wireguard_available'] and current['wireguard_interfaces']==before['wireguard_interfaces']
  wait(firewall_ready);proof['cerberus']=True;save('CERBERUS_BOOT_VERIFIED')
  old=switch.call(':put [/system resource get uptime]');save('RELAYX_REBOOT_REQUESTED')
  try:switch.call(':execute {/system reboot}')
  except Exception:pass
  def switch_ready():
   new=switch.call(':put [/system resource get uptime]');return new!=old and 0<uptime_seconds(new)<min(600,uptime_seconds(old))
  wait(switch_ready);proof['relayx']=True;save('RELAYX_BOOT_VERIFIED')
  for name in ['arrakis','caladan']:
   previous=nas_health(name);assert healthy_nas(previous);save(name.upper()+'_REBOOT_REQUESTED')
   if name=='arrakis':code="import json\nfrom truenas_api_client import Client\nwith Client(log_py_exceptions=False) as c:c.call('system.reboot','Authorized November 2 maintenance restart',{'delay':10})\nprint(json.dumps({'requested':True}))"
   else:code=nas.a.PRE+"call('system.reboot','Authorized November 2 maintenance restart',{'delay':10});print(json.dumps({'requested':True}))"
   nas.nas(name,code,timeout=60)
   def nas_ready():
    current=nas_health(name);return current['boot_id']!=previous['boot_id'] and healthy_nas(current)
   wait(nas_ready,1500);proof[name]=True;save(name.upper()+'_BOOT_VERIFIED')
  t.host('forge',MOUNTS,timeout=600);save('STORAGE_MOUNTS_VERIFIED')
  result=t.host('forge',HANDOFF,{'expected_vmids':sorted(EXPECTED),'proof':proof},timeout=60);assert result['scheduled'] and result['native_verifier_enabled'];save('FINAL_HOST_REBOOT_SCHEDULED_APPLICATION_ACCEPTANCE_PENDING')
  return
 except Exception as error:
  save('STOP_REQUIRES_REVIEW',error_type=type(error).__name__,installations_remain_held=True)
  if quiesced:
   try:
    assert all(healthy_nas(nas_health(name)) for name in ['arrakis','caladan']);t.host('forge',MOUNTS,timeout=600);result=t.host('forge',ABORT,timeout=1500);t.host('ctrl',CTRL_RESUME,timeout=90);save('ABORTED_CONSUMERS_RESTORED' if result['restore_failure_count']==0 else 'ABORTED_PARTIAL_RECOVERY',installations_remain_held=True)
   except Exception:save('STOP_REQUIRES_REVIEW',installations_remain_held=True)
  raise SystemExit(1)
if __name__=='__main__':
 try:main()
 except Exception as error:
  save('PREFLIGHT_STOP',error_type=type(error).__name__,installations_remain_held=True);raise SystemExit(1)
