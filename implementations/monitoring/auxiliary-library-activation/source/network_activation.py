"""Approved one-shot NetworkManager activation; never scheduled."""
import configparser,hashlib,json,pathlib,subprocess,threading,time

def run(a,timeout=10):
 p=subprocess.run(a,capture_output=True,text=True,timeout=timeout);assert p.returncode==0,'native_command_failed';return p.stdout

def network():
 out={};addresses=json.loads(run(['ip','-j','address','show']))
 out['addresses']=[{k:v for k,v in r.items() if k in ['ifindex','ifname','flags','mtu','master','link_type']}|{'addr_info':[{k:v for k,v in a.items() if k in ['family','local','prefixlen','scope','label','flags']} for a in r.get('addr_info',[])]} for r in addresses]
 out['routes']=[{k:v for k,v in r.items() if k not in ['expires','cache','used','lastuse']} for r in json.loads(run(['ip','-j','route','show','table','all']))]
 out['rules']=json.loads(run(['ip','-j','rule','show']))
 return hashlib.sha256(json.dumps(out,sort_keys=True).encode()).hexdigest()
def app_processes():
 result={}
 for n in ['plexmediaserver','seerr','sonarr','radarr','prowlarr','daemon-sabnzbd','sshd']:
  d=dict(r.split('=',1) for r in run(['systemctl','show',n+'.service','-p','LoadState','-p','ActiveState','-p','MainPID']).splitlines() if '=' in r)
  if d.get('LoadState')=='loaded':result[n]=d
 return result

def activate():
 before=app_processes();net=network();profiles={}
 for p in pathlib.Path('/etc/NetworkManager/system-connections').glob('*.nmconnection'):
  c=configparser.ConfigParser(interpolation=None);c.read(p);uuid=c.get('connection','uuid',fallback=None)
  if uuid:profiles[uuid]=c
 devices=[r.split(':') for r in run(['nmcli','-t','-f','DEVICE,TYPE,STATE','device','status']).splitlines()];count=0
 for row in devices:
  assert len(row)==3,'invalid_device_evidence';dev,kind,state=row
  if state=='connected (externally)' or kind=='loopback':continue
  assert kind=='ethernet' and state=='connected','nonwired_or_inactive_managed_interface'
  uuid=run(['nmcli','-g','GENERAL.CON-UUID','device','show',dev]).strip();c=profiles.get(uuid);assert c is not None,'persistent_profile_missing'
  assert c.get('ipv4','method',fallback=None)=='manual','dynamic_address_profile'
  assert c.get('connection','autoconnect',fallback='true').lower() in ['true','yes','1'],'autoconnect_disabled';count+=1
 assert count>0,'no_persistent_wired_profile'
 for p in pathlib.Path('/proc').iterdir():
  if not p.name.isdigit():continue
  try:assert (p/'comm').read_text().strip() not in ['dnf','dnf5','rpm','fwupdmgr','fwupdtool'],'maintenance_busy'
  except FileNotFoundError:pass
 old=int(run(['systemctl','show','NetworkManager.service','-p','MainPID','--value']).strip());assert old>0
 files=[p for directory in ['/etc/NetworkManager','/run/NetworkManager/system-connections'] for p in pathlib.Path(directory).rglob('*') if p.is_file() and not p.is_symlink()];cfg={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files};samples=[];done=threading.Event()
 def monitor():
  while not done.is_set():
   try:samples.append(network()==net)
   except Exception:samples.append(False)
   done.wait(.05)
 thread=threading.Thread(target=monitor);thread.start()
 try:run(['systemctl','restart','NetworkManager.service'],35);time.sleep(1)
 finally:done.set();thread.join(5)
 new=int(run(['systemctl','show','NetworkManager.service','-p','MainPID','--value']).strip());assert new>0 and new!=old,'network_manager_not_replaced'
 assert run(['systemctl','is-active','NetworkManager.service']).strip()=='active'
 assert network()==net and samples and all(samples),'kernel_network_changed'
 assert all(pathlib.Path(n).is_file() and hashlib.sha256(pathlib.Path(n).read_bytes()).hexdigest()==sha for n,sha in cfg.items()),'persistent_config_changed'
 assert app_processes()==before,'protected_application_process_changed'
 assert not any(x.endswith(' (deleted)') and '/lib' in x for x in (pathlib.Path('/proc')/str(new)/'maps').read_text().splitlines()),'new_process_retains_deleted_library'
 return {'observed_at':time.time(),'network_manager_replaced':True,'kernel_network_unchanged':True,'continuity_samples':len(samples),'all_samples_unchanged':True,'persistent_configuration_unchanged':True,'protected_application_processes_unchanged':True,'network_manager_deleted_code':False}
if __name__=='__main__':print(json.dumps(activate()))
