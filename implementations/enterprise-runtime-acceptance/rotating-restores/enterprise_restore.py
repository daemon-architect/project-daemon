#!/usr/bin/python3
"""Owned, NIC-free Enterprise restore tests; no forced stops or source mutation."""
import argparse,fcntl,json,os,pathlib,re,subprocess,time,uuid,sys
sys.path.insert(0,"/usr/local/lib/daemon")
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
ROOT=pathlib.Path('/var/lib/daemon/enterprise-restore-assurance')
CONFIG=pathlib.Path('/etc/daemon/enterprise-restore-assurance.json')
class Refused(Exception):pass
def cmd(args,timeout=30):
 p=subprocess.run(args,capture_output=True,text=True,timeout=timeout)
 if p.returncode:raise Refused('Native command failed: '+pathlib.Path(args[0]).name)
 return p.stdout
def read(p,default=None):
 try:return json.loads(pathlib.Path(p).read_text())
 except FileNotFoundError:return default
def save(p,value):
 p=pathlib.Path(p);tmp=p.with_suffix('.pending');tmp.write_text(json.dumps(value,indent=2));tmp.chmod(0o600);tmp.replace(p)
def get(cfg,path):return json.loads(cmd(['pvesh','get','/nodes/'+cfg['node']+path,'--output-format','json']))
def next_maintenance(now):
 local=datetime.fromtimestamp(now,ZoneInfo('America/New_York'));n=local.replace(hour=4,minute=0,second=0,microsecond=0)
 if n.timestamp()<=now:n=(local+timedelta(days=1)).replace(hour=4,minute=0,second=0,microsecond=0)
 return n.timestamp()
def validate_backup_settings(text):
 settings={}
 for line in text.splitlines():
  if line.startswith('['):break
  if ': ' in line:
   key,value=line.split(': ',1);settings[key]=value
 if any(k.startswith(('hostpci','usb','virtiofs')) or k in ['args','hookscript'] for k in settings):raise Refused('Backup contains hardware or execution mappings')
 return settings
def owned(config,report):
 return config.get('name')==report['test_name'] and config.get('description')=='enterprise-restore-assurance:'+report['run_id']
def isolation(config):
 return not any(re.fullmatch(r'net\d+',k) for k in config) and int(config.get('onboot',0))==0 and not any(k.startswith(('hostpci','usb','virtiofs')) or k in ['args','hookscript'] for k in config)
def owned_disks(config,cfg):
 prefix=cfg['restore_storage']+':vm-'+str(cfg['test_vmid'])+'-';count=0
 for key,value in config.items():
  if not re.fullmatch(r'(?:scsi|virtio|sata|ide|efidisk|tpmstate|unused)\d+',key):continue
  if 'media=cdrom' in value:
   if value.split(',',1)[0]!='none':return False
   continue
  if not value.split(',',1)[0].startswith(prefix):return False
  count+=1
 return count>0
def qga(cfg,report,script,timeout=30):
 value=json.loads(cmd(['qm','guest','exec',str(cfg['test_vmid']),'--','python3','-c',script],timeout))
 if not value.get('exited') or value.get('exitcode')!=0:raise Refused('Isolated guest inspection failed')
 return json.loads(value.get('out-data',''))
def transport_capable(info,transport):
 enabled={row.get('name') for row in info.get('supported_commands',[]) if row.get('enabled') is True}
 required={'guest-ping'} if transport=='serial' else {'guest-ping','guest-exec','guest-exec-status'} if transport=='qga' else None
 return required is not None and required<=enabled
def inspect_guest(cfg,report,profile,script,timeout=60):
 if profile.get('inspection_transport','qga')=='serial':
  from serial_restore_probe import inspect
  return inspect(profile,cfg['test_vmid'],report['run_id'],script,timeout,node=cfg['node'])
 return qga(cfg,report,script,timeout)
def guest_script(profile,marker):
 # Values are fixed profile identifiers and a random nonsensitive test marker.
 script='''import json,subprocess,pathlib,urllib.request,urllib.error,ssl,socket,time
checks=[]
def check(name,ok):checks.append({'name':name,'passed':bool(ok)})
def active(name):return subprocess.run(['systemctl','is-active',name],capture_output=True,text=True,timeout=10).stdout.strip()=='active'
def http(url,expected):
 try:
  with urllib.request.urlopen(url,timeout=8) as r:return r.status in expected
 except urllib.error.HTTPError as e:return e.code in expected
 except Exception:return False
check('Restored operating system readable',pathlib.Path('/etc/os-release').is_file())
profile='''+repr(profile)+'''
if profile=='ctrl':
 check('Phoenix API active',active('phoenix-api.service'))
 try:
  context=ssl.create_default_context(cafile='/etc/daemon/pki/phoenix/root-ca.crt');sock=socket.create_connection(('127.0.0.1',9400),timeout=8)
  with context.wrap_socket(sock,server_hostname='phoenix.daemon.home.arpa') as s:
   s.sendall(b'GET /api/v1/session HTTP/1.1\\r\\nHost: phoenix.daemon.home.arpa:9400\\r\\nConnection: close\\r\\n\\r\\n');data=b''
   while len(data)<65536:
    part=s.recv(8192)
    if not part:break
    data+=part
  head,body=data.split(b'\\r\\n\\r\\n',1);value=json.loads(body);ok=b' 200 ' in head.split(b'\\r\\n')[0] and type(value.get('authenticated')) is bool
 except Exception:ok=False
 check('Phoenix trusted TLS and session response',ok)
elif profile=='log':
 check('Rsyslog active',active('rsyslog.service'));check('System journal active',active('systemd-journald.service'))
 check('Restored Rsyslog configuration valid',subprocess.run(['/usr/sbin/rsyslogd','-N1'],capture_output=True,text=True,timeout=15).returncode==0)
 marker='''+repr(marker)+''';subprocess.run(['logger','--tag','daemon-isolated-restore',marker],check=True,timeout=10);time.sleep(2)
 q=subprocess.run(['journalctl','-t','daemon-isolated-restore','--since','2 minutes ago','--output=cat','--no-pager'],capture_output=True,text=True,timeout=10);check('New local log marker retrievable',q.returncode==0 and marker in q.stdout)
 local=False
 for name in ['/var/log/syslog','/var/log/messages']:
  p=pathlib.Path(name)
  if p.is_file():
   with p.open('rb') as f:f.seek(max(0,p.stat().st_size-65536));local=local or marker.encode() in f.read(65536)
 check('New marker written by restored Rsyslog',local)
elif profile=='mon':
 for unit in ['grafana-server.service','prometheus.service','alertmanager.service']:check(unit,active(unit))
 check('Prometheus ready response',http('http://127.0.0.1:9090/-/ready',[200]));check('Grafana health response',http('http://127.0.0.1:3000/api/health',[200]))
elif profile=='wazuh':
 for unit in ['wazuh-manager.service','wazuh-indexer.service','wazuh-dashboard.service']:check(unit,active(unit))
 q=subprocess.run(['/var/ossec/bin/wazuh-control','status'],capture_output=True,text=True,timeout=15);required=['wazuh-modulesd','wazuh-monitord','wazuh-logcollector','wazuh-remoted','wazuh-syscheckd','wazuh-analysisd','wazuh-execd','wazuh-db','wazuh-apid'];running={line.split()[0] for line in q.stdout.splitlines() if ' is running' in line};check('Wazuh required manager component processes',q.returncode in [0,1] and set(required)<=running)
 # Socket readiness is reported separately from trusted HTTPS and authenticated APIs.
 for port,name in [(55000,'Manager API socket'),(9200,'Indexer socket'),(443,'Dashboard socket')]:
  try:
   with socket.create_connection(('127.0.0.1',port),timeout=5):ok=True
  except Exception:ok=False
  check(name,ok)
print(json.dumps({'checks':checks,'passed':all(x['passed'] for x in checks)}))'''
 if profile=='mon':
  import inspect
  from local_service_probes import grafana_health
  script=script.replace("http('http://127.0.0.1:3000/api/health',[200])",'grafana_health()')
  return inspect.getsource(grafana_health)+'\n'+script
 return script
def cleanup(cfg,report):
 vmid=str(cfg['test_vmid']);task=report.get('task');base='/qemu/'+vmid
 if task:
  status=get(cfg,'/tasks/'+task+'/status')
  if status.get('status')!='stopped':
   parts=task.split(':')
   if len(parts)<8 or parts[1]!=cfg['node'] or parts[5]!='qmrestore' or parts[6]!=vmid:raise Refused('Task ownership validation failed')
   cmd(['pvesh','delete','/nodes/'+cfg['node']+'/tasks/'+task],20)
   for _ in range(30):
    if get(cfg,'/tasks/'+task+'/status').get('status')=='stopped':break
    time.sleep(2)
   else:raise Refused('Owned native restore did not stop')
 resources=json.loads(cmd(['pvesh','get','/cluster/resources','--output-format','json']))
 if not any(x.get('vmid')==cfg['test_vmid'] for x in resources):return 'temporary_vm_removed'
 config=get(cfg,base+'/config')
 if not owned(config,report):raise Refused('Cleanup guest ownership failed')
 if not owned_disks(config,cfg):raise Refused('Cleanup disk ownership failed; source volumes will not be touched')
 if get(cfg,base+'/status/current')['status']!='stopped':cmd(['qm','shutdown',vmid,'--timeout','90'],100)
 if get(cfg,base+'/status/current')['status']!='stopped':raise Refused('Graceful shutdown not accepted; no forced stop allowed')
 if not owned(get(cfg,base+'/config'),report):raise Refused('Cleanup ownership changed')
 cmd(['qm','destroy',vmid,'--purge','1'],90);return 'temporary_vm_removed'
def guard_cleanup(cfg):
 report=read(ROOT/'active.json',{})
 if not report or report.get('cleanup')=='temporary_vm_removed':return
 if time.time()<report.get('deadline',0) and next_maintenance(time.time())-time.time()>1800:return
 try:report['cleanup']=cleanup(cfg,report)
 except Exception as error:report.update(cleanup='needs_review',cleanup_error=type(error).__name__)
 report.update(state='expired',finished_at=time.time());save(ROOT/'active.json',report)
def guard(cfg):
 guard_cleanup(cfg)
 active=read(ROOT/'active.json',{})
 save(ROOT/'guard-heartbeat.json',{'observed_at':time.time(),'cleanup_attention':active.get('cleanup')=='needs_review'})
def timer_contract(name,now):
 try:
  raw=cmd(['systemctl','show',name,'--property=ActiveState,UnitFileState,NextElapseUSecRealtime'],5);values=dict(l.split('=',1) for l in raw.splitlines() if '=' in l);deadline=values.get('NextElapseUSecRealtime','')
  epoch=float(cmd(['date','--date='+deadline,'+%s'],5)) if deadline and deadline!='n/a' else 0
  return {'enabled':values.get('UnitFileState')=='enabled','active':values.get('ActiveState')=='active','future_deadline':epoch>now,'next_at':epoch or None}
 except Exception:return {'enabled':False,'active':False,'future_deadline':False,'next_at':None}
def automation_health(now):
 rotation=timer_contract('daemon-enterprise-restore.timer',now);expiry=timer_contract('daemon-enterprise-restore-guard.timer',now);heartbeat=read(ROOT/'guard-heartbeat.json',{});age=now-heartbeat.get('observed_at',0);recent=0<=age<=180 and heartbeat.get('cleanup_attention') is False
 healthy=recent and all(x.get(k) is True for x in [rotation,expiry] for k in ['enabled','active','future_deadline'])
 return {'healthy':healthy,'rotation':rotation,'expiry_guard':expiry,'guard_recent':recent,'guard_checked_at':heartbeat.get('observed_at')}
def controller_reference(profile):
 if profile.get('id')!='ctrl':return None
 from controller_identity_recovery import current_reference,IdentityRefused
 try:return current_reference(cmd,profile)
 except (IdentityRefused,ValueError,KeyError):raise Refused('Current controller identity reference unavailable; no restore started') from None

def verify_controller_identity(cfg,report,profile,reference):
 if profile.get('id')!='ctrl':return
 from controller_identity_recovery import guest_script,owned_isolated,receipt,IdentityRefused
 config=get(cfg,'/qemu/'+str(cfg['test_vmid'])+'/config')
 if not owned(config,report) or not isolation(config) or not owned_disks(config,cfg) or not owned_isolated(config,cfg,report):raise Refused('Controller identity inspection lacks exact isolated ownership')
 try:
  data=inspect_guest(cfg,report,profile,guest_script(reference),45);value=receipt(data,report,time.time())
 except (IdentityRefused,ValueError,KeyError):raise Refused('Protected controller identity checks could not complete') from None
 save(ROOT/'inventory-identity-recovery-current.json',value);report.setdefault('checks',[]).append({'name':'Current protected management identity in isolated copy','passed':value['passed']})
 if not value['passed']:raise Refused('Recovered controller identity does not match current protected state')

def run(cfg,profile_id):
 profile=next(x for x in cfg['profiles'] if x['id']==profile_id);now=time.time();report={'run_id':uuid.uuid4().hex,'profile':profile_id,'source_vmid':profile['source_vmid'],'test_vmid':cfg['test_vmid'],'test_name':'VERIFY-'+profile_id.upper(),'started_at':now,'deadline':min(now+5400,next_maintenance(now)-1800),'state':'preflight','cleanup':'not_needed','network_disconnected':False,'onboot_disabled':False};created=False
 if profile.get('inspection_transport','qga')=='serial':
  from serial_restore_probe import protected_password
  protected_password(profile)
 bandwidth=cfg.get('restore_bandwidth_kib',32768)
 if type(bandwidth) is not int or not 8192<=bandwidth<=65536:raise Refused('Invalid bounded restore bandwidth')
 if next_maintenance(now)-now<10800:raise Refused('Test is too close to the protected maintenance window')
 for operation in ['is-enabled','is-active']:
  cmd(['systemctl',operation,'daemon-enterprise-restore-guard.timer'],10)
 safety=automation_health(now)
 if not safety['guard_recent'] or not all(safety['expiry_guard'].get(k) is True for k in ['enabled','active','future_deadline']):raise Refused('Independent expiry guard heartbeat or future deadline is unavailable')
 active=read(ROOT/'active.json',{})
 if active and active.get('cleanup') not in ['temporary_vm_removed','not_needed']:raise Refused('Previous test cleanup remains unresolved')
 resources=json.loads(cmd(['pvesh','get','/cluster/resources','--output-format','json']))
 if any(x.get('vmid')==cfg['test_vmid'] for x in resources):raise Refused('Reserved test VMID is occupied')
 if not any(x.get('vmid')==profile['source_vmid'] and x.get('status')=='running' for x in resources):raise Refused('Source Enterprise guest is not running; no automatic test during an outage')
 info=json.loads(cmd(['qm','guest','cmd',str(profile['source_vmid']),'info'],15))
 if not transport_capable(info,profile.get('inspection_transport','qga')):raise Refused('Source guest-agent policy does not support the configured inspection transport; no restore started')
 tasks=json.loads(cmd(['pvesh','get','/nodes/'+cfg['node']+'/tasks','--source','active','--output-format','json']))
 if tasks:raise Refused('An active hypervisor task must finish before restore acceptance')
 if get(cfg,'/storage/'+cfg['restore_storage']+'/status').get('avail',0)<150*1024**3:raise Refused('Insufficient local restore headroom')
 if get(cfg,'/status')['memory']['available']<24*1024**3:raise Refused('Insufficient host memory headroom')
 backups=[x for x in get(cfg,'/storage/'+cfg['backup_storage']+'/content') if x.get('content')=='backup' and x.get('vmid')==profile['source_vmid']]
 if not backups:raise Refused('No source backup')
 backup=max(backups,key=lambda x:x.get('ctime',0))
 if not 0<=now-backup['ctime']<=48*3600:raise Refused('Source backup is older than 48 hours')
 settings=validate_backup_settings(cmd(['pvesm','extractconfig',backup['volid']],30));identity_reference=controller_reference(profile);report.update(backup_created_at=backup['ctime'],backup=backup['volid'],state='restoring',cleanup='pending');save(ROOT/'active.json',report)
 args=['pvesh','create','/nodes/'+cfg['node']+'/qemu','--vmid',str(cfg['test_vmid']),'--archive',backup['volid'],'--storage',cfg['restore_storage'],'--unique','1','--start','0','--onboot','0','--name',report['test_name'],'--description','enterprise-restore-assurance:'+report['run_id'],'--bwlimit',str(bandwidth),'--output-format','json']
 for k in settings:
  if re.fullmatch(r'net\d+',k):args+=['--'+k,'virtio,link_down=1']
 try:
  # pvesh uses the native synchronous CLI worker path. Keep its output private
  # while discovering the actual UPID, so the independent guard can cancel only
  # this owned restore if its lease expires. A short subprocess timeout would
  # abandon a still-running native worker.
  created=True;logpath=ROOT/(report['run_id']+'.restore.log')
  with logpath.open('w') as log:
   logpath.chmod(0o600);process=subprocess.Popen(args,stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL);report['cli_pid']=process.pid;save(ROOT/'active.json',report);deadline=min(time.time()+2400,report['deadline']-1000)
   while time.time()<deadline:
    if not report.get('task'):
     tasks=json.loads(cmd(['pvesh','get','/nodes/'+cfg['node']+'/tasks','--source','active','--output-format','json']))
     matches=[t for t in tasks if t.get('type')=='qmrestore' and str(t.get('id'))==str(cfg['test_vmid'])]
     if len(matches)==1:report['task']=matches[0]['upid'];save(ROOT/'active.json',report)
    if process.poll() is not None:break
    time.sleep(5)
   else:raise Refused('Restore deadline exceeded')
  if process.returncode!=0:raise Refused('Native restore task failed')
  if not report.get('task'):
   candidate=json.loads(logpath.read_text().strip().splitlines()[-1]);parts=candidate.split(':')
   if len(parts)<8 or parts[5]!='qmrestore' or parts[6]!=str(cfg['test_vmid']):raise Refused('Restore task identity unavailable')
   report['task']=candidate;save(ROOT/'active.json',report)
  task=get(cfg,'/tasks/'+report['task']+'/status')
  if task.get('status')!='stopped' or task.get('exitstatus')!='OK':raise Refused('Native restore completion not accepted')
  config=get(cfg,'/qemu/'+str(cfg['test_vmid'])+'/config')
  if not owned(config,report):raise Refused('Restored ownership marker differs')
  for key,value in list(config.items()):
   if re.fullmatch(r'(?:scsi|virtio|sata|ide)\d+',key) and 'media=cdrom' in value and value.split(',',1)[0]!='none':
    volume=value.split(',',1)[0]
    if 'cloudinit' in volume and not volume.startswith(cfg['restore_storage']+':vm-'+str(cfg['test_vmid'])+'-'):raise Refused('External cloud-init disk reference; boot and cleanup refused')
    cmd(['qm','set',str(cfg['test_vmid']),'--'+key,'none,media=cdrom'])
  config=get(cfg,'/qemu/'+str(cfg['test_vmid'])+'/config')
  if not owned_disks(config,cfg):raise Refused('Restored disk ownership differs; boot refused')
  nets=[k for k in config if re.fullmatch(r'net\d+',k)];args=['qm','set',str(cfg['test_vmid']),'--onboot','0','--tags','temporary;isolated-restore','--cores',str(profile['cores']),'--memory',str(profile['memory']),'--agent','enabled=1']
  if nets:args+=['--delete',','.join(nets)]
  cmd(args);config=get(cfg,'/qemu/'+str(cfg['test_vmid'])+'/config')
  if not isolation(config):raise Refused('Network or boot isolation verification failed')
  report.update(state='booting',network_disconnected=True,onboot_disabled=True);save(ROOT/'active.json',report);cmd(['qm','start',str(cfg['test_vmid'])],90)
  deadline=min(time.time()+600,report['deadline']-600)
  while time.time()<deadline:
   try:cmd(['qm','guest','cmd',str(cfg['test_vmid']),'ping'],5);break
   except Exception:time.sleep(3)
  else:raise Refused('Restored guest agent did not become ready')
  if profile.get('isolated_ipv4'):
   import ipaddress
   address=str(ipaddress.IPv4Address(profile['isolated_ipv4']))
   if not ipaddress.ip_address(address).is_private:raise Refused('Isolated binding must use the configured private source address')
   script="import json,subprocess,socket;address="+repr(address)+";interfaces=json.loads(subprocess.check_output(['ip','-j','-4','addr','show','dev','lo'],text=True));present=any(x.get('local')==address for i in interfaces for x in i.get('addr_info',[]));subprocess.run(['ip','addr','add',address+'/32','dev','lo'],check=True,capture_output=True) if not present else None;s=socket.socket();s.bind((address,0));s.close();print(json.dumps({'bound':True}))"
   binding=inspect_guest(cfg,report,profile,script,45)
   if binding.get('bound') is not True:raise Refused('Isolated service bind address unavailable')
   report['loopback_binding_provided']=True;save(ROOT/'active.json',report)
  report['state']='application_checks';save(ROOT/'active.json',report);deadline=min(time.time()+480,report['deadline']-180)
  while time.time()<deadline:
   try:
    value=inspect_guest(cfg,report,profile,guest_script(profile_id,'restore-acceptance-'+report['run_id']),60);report['checks']=value['checks'];save(ROOT/'active.json',report)
    if value.get('passed'):break
   except Exception as error:report['check_error']=type(error).__name__
   time.sleep(10)
  else:raise Refused('Restored application acceptance did not pass')
  verify_controller_identity(cfg,report,profile,identity_reference)
  report.update(state='verified',verified_at=time.time(),inspection_transport=profile.get('inspection_transport','qga'),scope='Backup restored to local storage and booted with no NICs. Source service addresses are provided on loopback solely for local bind/startup guards. Restored local application readiness checked through the configured local inspection transport. Production routing, upstream ingestion, NAS-data restoration and clean installation remain separate.')
 except Exception as error:report.update(last_phase=report.get('state'),state='failed',error_type=type(error).__name__,failure_reason=str(error) if isinstance(error,Refused) else 'Isolated verification could not complete; inspect the protected local receipt')
 finally:
  if created:
   try:report['cleanup']=cleanup(cfg,report)
   except Exception as error:report.update(cleanup='needs_review',cleanup_error=type(error).__name__)
  report['finished_at']=time.time();report['duration_seconds']=round(report['finished_at']-now);save(ROOT/'active.json',report);save(ROOT/(report['run_id']+'.json'),report)
  history=read(ROOT/'profiles.json',{});history[profile_id]=report;save(ROOT/'profiles.json',history)
 return report
def status(cfg):
 now=time.time();history=read(ROOT/'profiles.json',{});active=read(ROOT/'active.json',{});profiles=[]
 for p in cfg['profiles']:
  raw=history.get(p['id'],{});last={k:raw[k] for k in ['state','cleanup','verified_at','duration_seconds','backup_created_at','network_disconnected','onboot_disabled','checks','scope','loopback_binding_provided','inspection_transport','last_phase','failure_reason','error_type'] if k in raw};profiles.append({'id':p['id'],'name':p['name'],'source_vmid':p.get('source_vmid'),'last_test':last,'current':last.get('state')=='verified' and last.get('cleanup')=='temporary_vm_removed' and 0<=now-last.get('verified_at',0)<=35*86400})
 for p in profiles:
  last=p['last_test']
  if last.get('inspection_transport')=='serial' and 'through the guest agent' in last.get('scope',''):
   last['scope']=last['scope'].replace('through the guest agent','through the protected serial console');last['scope_note']='Transport wording normalized from the recorded inspection method; original native receipt retained.'
 running=active and not active.get('finished_at');automation=automation_health(now);good=all(p['current'] for p in profiles) and automation['healthy']
 return {'schema_version':1,'available':True,'observed_at':now,'automation':automation,'state':'checking' if running else 'healthy' if good else 'attention','profiles':profiles,'active':{'name':active.get('profile'),'phase':active.get('state'),'started_at':active.get('started_at')} if running else None,'schedule':('Daily eligibility at 00:15 Eastern · Weekly rotating acceptance · No catch-up · '+('Automation verified' if automation['healthy'] else 'Rotation schedule not confirmed' if not all(automation['rotation'].get(k) for k in ['enabled','active','future_deadline']) else 'Expiry guard needs attention')),'cleanup_attention':active.get('cleanup')=='needs_review','last_admission':read(ROOT/'admission.json',{})}
def main():
 parser=argparse.ArgumentParser();parser.add_argument('action',choices=['run','cycle','guard','status']);parser.add_argument('profile',nargs='?');args=parser.parse_args();ROOT.mkdir(mode=0o700,parents=True,exist_ok=True);cfg=read(CONFIG)
 if args.action=='status':print(json.dumps(status(cfg)));return
 if args.action=='guard':guard(cfg);print(json.dumps({'guard_checked':True}));return
 with (ROOT/'lock').open('a') as lock:
  try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:raise SystemExit('Restore verification is already running')
  if args.action=='cycle':
   history=read(ROOT/'profiles.json',{});profile=min(cfg['profiles'],key=lambda p:history.get(p['id'],{}).get('verified_at',0))['id'];verified=[history.get(p['id'],{}).get('verified_at',0) for p in cfg['profiles']]
   if all(verified) and time.time()-max(verified)<7*86400:
    value={'profile':profile,'state':'not_due','observed_at':time.time(),'reason':'A rotating acceptance passed within the last seven days'};save(ROOT/'admission.json',value);print(json.dumps(value));return
   prior=history.get(profile,{})
   if prior.get('state')=='failed' and time.time()-prior.get('finished_at',0)<86400:
    value={'profile':profile,'state':'deferred','observed_at':time.time(),'reason':'Failed-test retry limited to once per day'};save(ROOT/'admission.json',value);print(json.dumps(value));return
  else:profile=args.profile
  try:result=run(cfg,profile)
  except Refused as error:
   value={'profile':profile,'state':'deferred','observed_at':time.time(),'reason':str(error)};save(ROOT/'admission.json',value);print(json.dumps(value));return
  save(ROOT/'admission.json',{'profile':profile,'state':'admitted','observed_at':result['started_at']});print(json.dumps({'profile':profile,'state':result['state'],'cleanup':result['cleanup'],'duration_seconds':result['duration_seconds']}))
  if result['state']!='verified' or result['cleanup']!='temporary_vm_removed':raise SystemExit(1)
if __name__=='__main__':main()
