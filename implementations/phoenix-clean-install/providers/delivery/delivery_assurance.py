"""Bounded receipt collection and source-correlated delivery verification.
Existing SSH keys retain administrative server authority; fixed client commands
are not a claim of server-enforced read-only access.
"""
import concurrent.futures,copy,datetime,fcntl,ipaddress,json,math,os,pathlib,re,shlex,stat,subprocess,tempfile,time
CONFIG=pathlib.Path('/etc/daemon/delivery-provider/site.json')
STATE=pathlib.Path('/var/lib/phoenix-delivery/current.json')
QUERY=pathlib.Path('/usr/local/libexec/daemon-delivery-query.py')
READ="import pathlib;print(pathlib.Path('/var/lib/daemon/coverage-guard/current.json').read_text())"
STATES=('verified','pending','unverified','stale','not-submitted','query-failed','identity-review')
PATHS=frozenset({'parsed-syslog','host-log','other-log-path'})
def strict_loads(text):
 def constant(value):raise ValueError('Nonfinite JSON rejected')
 def fraction(value):
  number=float(value)
  if not math.isfinite(number):raise ValueError('Nonfinite JSON rejected')
  return number
 return json.loads(text,parse_constant=constant,parse_float=fraction)
def number(value):return type(value) in [int,float] and math.isfinite(value)
def fresh(stamp,now,age):return number(stamp) and number(now) and stamp>0 and now>0 and 0<=now-stamp<age

def protected(path,maximum,private=False):
 p=pathlib.Path(path);s=p.lstat()
 if not stat.S_ISREG(s.st_mode) or s.st_uid!=0 or s.st_mode&(0o077 if private else 0o022) or s.st_size>maximum:raise ValueError('Unsafe protected source')
 return p

def private_address(value):
 if not isinstance(value,str):raise ValueError('Explicit private address required')
 a=ipaddress.ip_address(value)
 if a.version!=4 or not any(a in ipaddress.ip_network(x) for x in ['10.0.0.0/8','172.16.0.0/12','192.168.0.0/16']):raise ValueError('Peer must be explicit private IPv4')
 return str(a)

def validate_config(cfg):
 if not isinstance(cfg,dict) or set(cfg)!={'schema','identity_file','known_hosts_file','targets','query_peer'} or cfg['schema']!='daemon.phoenix.delivery.v1':raise ValueError('Unknown delivery configuration')
 for field in ['identity_file','known_hosts_file']:
  if not isinstance(cfg[field],str) or not pathlib.Path(cfg[field]).is_absolute():raise ValueError('Explicit protected path required')
 targets=cfg['targets']
 if not isinstance(targets,list) or not 1<=len(targets)<=16:raise ValueError('Invalid target cohort')
 names=set();locals_=0
 for row in targets:
  if not isinstance(row,dict) or set(row)!={'name','address','vmid'} or not isinstance(row['name'],str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}',row['name']) or row['name'] in names:raise ValueError('Invalid or duplicate source')
  names.add(row['name'])
  if row['address'] is None:
   locals_+=1
   if row['vmid'] is not None:raise ValueError('Local guest execution is forbidden')
  else:private_address(row['address'])
  if row['vmid'] is not None and (type(row['vmid']) is not int or not 100<=row['vmid']<=999999):raise ValueError('Invalid guest reference')
 if locals_!=1:raise ValueError('Exactly one local source required')
 private_address(cfg['query_peer']);return cfg

def peers(cfg):return sorted({x['address'] for x in cfg['targets'] if x['address']}|{cfg['query_peer']},key=ipaddress.ip_address)
def policy(cfg):return '[Service]\nIPAddressAllow=\nIPAddressDeny=\nIPAddressDeny=any\n'+''.join('IPAddressAllow='+x+'/32\n' for x in peers(cfg))

def load_config(path=None):
 cfg=validate_config(strict_loads(protected(path or CONFIG,32768,True).read_text()));protected(cfg['identity_file'],32768,True);pins=protected(cfg['known_hosts_file'],1048576)
 for address in peers(cfg):
  p=subprocess.run(['ssh-keygen','-F',address,'-f',str(pins)],capture_output=True,timeout=4)
  if p.returncode!=0 or not p.stdout.strip():raise ValueError('Previously verified host pin missing')
 return cfg

def ssh(cfg,address,command):
 private_address(address)
 if address not in peers(cfg):raise ValueError('Unregistered peer')
 return ['ssh','-F','/dev/null','-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','GlobalKnownHostsFile=/dev/null','-o','IdentitiesOnly=yes','-o','IdentityAgent=none','-o','ForwardAgent=no','-o','ClearAllForwardings=yes','-o','ConnectTimeout=4','-o','UserKnownHostsFile='+cfg['known_hosts_file'],'-i',cfg['identity_file'],'root@'+address,shlex.join(command)]

def collect(cfg,target,run=subprocess.run,now=time.time):
 args=['python3','-c',READ]
 if target['vmid'] is not None:args=['qm','guest','exec',str(target['vmid']),'--timeout','10','--',*args]
 if target['address']:args=ssh(cfg,target['address'],args)
 try:
  r=run(args,capture_output=True,text=True,timeout=18)
  if r.returncode or len(r.stdout)>65536:raise ValueError('Source unavailable')
  value=strict_loads(r.stdout)
  if target['vmid'] is not None:
   if not isinstance(value,dict) or value.get('exitcode')!=0 or not (value.get('exited') is True or type(value.get('exited')) is int and value['exited']==1) or value.get('out-truncated') not in [None,False,0]:raise ValueError('Guest response incomplete')
   value=strict_loads(value['out-data'])
  if not isinstance(value,dict) or not number(value.get('observed_at')) or not isinstance(value.get('state'),str):raise ValueError('Invalid source receipt')
  for field in ['actions','changes']:
   if not isinstance(value.get(field,[]),list) or len(json.dumps(value.get(field,[])))>32768:raise ValueError('Invalid bounded source details')
  if not isinstance(value.get('reason',''),str) or len(value.get('reason',''))>2048:raise ValueError('Invalid source reason')
  return {'name':target['name'],'state':value['state'] if fresh(value['observed_at'],now(),1200) else 'stale','observed_at':value['observed_at'],'configuration_valid':value.get('configuration_valid'),'agent_state':value.get('agent_state'),'reason':value.get('reason'),'changes':value.get('changes',[]),'actions':value.get('actions',[])[-10:],'delivery_probe':value.get('delivery_probe',{})}
 except Exception:return {'name':target['name'],'state':'unavailable','reason':'Recovery receipt unavailable; no remote action attempted'}

def probe_valid(probe,now):
 return isinstance(probe,dict) and probe.get('submitted') is True and isinstance(probe.get('probe_id'),str) and bool(re.fullmatch(r'[a-f0-9]{32}',probe['probe_id'])) and fresh(probe.get('started_at'),now,1800) and isinstance(probe.get('expected_hostname'),str) and bool(re.fullmatch(r'[A-Za-z0-9_.-]{1,253}',probe['expected_hostname']))

def verified(value):
 return isinstance(value,dict) and value.get('state')=='verified' and value.get('source_identity_matched') is True and value.get('partial') is False and type(value.get('indexed_count')) is int and 0<value['indexed_count']<=100 and isinstance(value.get('observed_paths'),list) and len(value['observed_paths'])<=3 and all(isinstance(x,str) and x in PATHS for x in value['observed_paths'])

def prepare_delivery(rows,previous,now):
 pending={};old={x['name']:x for x in previous.get('hosts',[]) if isinstance(x,dict) and isinstance(x.get('name'),str)} if isinstance(previous,dict) and isinstance(previous.get('hosts',[]),list) else {}
 for row in rows:
  row['collection_state']=row['state'];probe=row.pop('delivery_probe',{});prior=old.get(row['name'],{}).get('delivery',{});prior=prior if isinstance(prior,dict) else {}
  delivery={'state':'not-submitted','started_at':probe.get('started_at') if isinstance(probe,dict) and number(probe.get('started_at')) else None,'last_verified_at':prior.get('last_verified_at') if number(prior.get('last_verified_at')) else None}
  if isinstance(probe,dict) and probe.get('submitted') is True:
   if not probe_valid(probe,now):delivery['state']='stale' if number(probe.get('started_at')) and not fresh(probe['started_at'],now,1800) else 'unverified';delivery['reason_code']='invalid_or_old_probe'
   else:
    delivery['probe_id']=probe['probe_id']
    if prior.get('probe_id')==probe['probe_id'] and verified(prior) and number(prior.get('last_verified_at')) and probe['started_at']<=prior['last_verified_at']<=now:delivery={**{k:prior[k] for k in ['state','probe_id','started_at','last_verified_at','indexed_count','source_identity_matched','partial','observed_paths'] if k in prior},'cached':True}
    else:delivery['state']='pending';pending[row['name']]=probe
  row['delivery']=delivery
 return pending

def query_delivery(cfg,probes,run=subprocess.run):
 if not probes:return {}
 try:
  worker=protected(QUERY,16384).read_text();args=ssh(cfg,cfg['query_peer'],['python3','-c',worker]);r=run(args,input=json.dumps(probes),capture_output=True,text=True,timeout=20)
  if r.returncode or len(r.stdout)>65536:raise ValueError('Query unavailable')
  result=strict_loads(r.stdout)
  if not isinstance(result,dict) or not isinstance(result.get('sources'),dict):raise ValueError('Invalid query receipt')
  return result
 except Exception:return {'checked_at':time.time(),'sources':{name:{'state':'query-failed','source_identity_matched':False} for name in probes}}

def finish_delivery(rows,result,now=None):
 now=time.time() if now is None else now;valid=isinstance(result,dict) and fresh(result.get('checked_at'),now,60) and isinstance(result.get('sources'),dict)
 for row in rows:
  delivery=row['delivery']
  if delivery['state']=='pending' and not delivery.get('cached'):
   found=result['sources'].get(row['name']) if valid else None
   if not isinstance(found,dict):found={'state':'query-failed','source_identity_matched':False}
   state=found.get('state');good=verified(found)
   if state=='verified' and not good:state='unverified'
   if state not in ['verified','unverified','identity-review','query-failed']:state='query-failed'
   delivery.update(state=state,checked_at=result['checked_at'] if valid else None,cached=False)
   delivery['indexed_count']=found.get('indexed_count') if type(found.get('indexed_count')) is int and 0<=found['indexed_count']<=100 else 0
   delivery['source_identity_matched']=found.get('source_identity_matched') is True
   delivery['partial']=found.get('partial') is not False
   paths=found.get('observed_paths');delivery['observed_paths']=paths if isinstance(paths,list) and len(paths)<=3 and all(isinstance(x,str) and x in PATHS for x in paths) else []
   if good and valid:delivery['last_verified_at']=result['checked_at']
   elif state=='unverified' and found.get('indexed_count')==0 and found.get('partial') is False and number(delivery.get('started_at')) and 0<=now-delivery['started_at']<120:
    delivery.update(state='pending',index_grace_seconds_remaining=round(120-(now-delivery['started_at']),1))
  if row['collection_state']=='healthy':
   if verified(delivery) and fresh(delivery.get('last_verified_at'),now,1800):
    stamp=datetime.datetime.fromtimestamp(delivery['last_verified_at'],datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC');row['reason']='Agent and subscriptions healthy; test log delivery to Security Onion verified '+stamp+'. Checks every 15 minutes; evidence expires after 30 minutes. This does not prove every event type.'
   else:
    row['state']='review';row['reason']='Agent and subscriptions healthy; Security Onion test log delivery '+delivery['state']+'. No automatic restart is triggered by a missing test log.'
    if delivery.get('index_grace_seconds_remaining') is not None:row['reason']='New Security Onion test log is inside the 120-second indexing grace period; delivery is pending, not verified. No restart is triggered.'
 return rows

def evaluate(cfg,previous,collector=collect,query=query_delivery):
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(lambda target:collector(cfg,target),cfg['targets']))
 pending=prepare_delivery(rows,previous,time.time());finish_delivery(rows,query(cfg,pending));return {'schema_version':1,'available':True,'observed_at':time.time(),'hosts':rows,'delivery_summary':{state:sum(x['delivery']['state']==state for x in rows) for state in STATES},'transport':'explicit_pinned_ssh','policy':{'interval_seconds':300,'jitter_seconds':60,'collector_interval_seconds':300,'collector_jitter_seconds':30,'delivery_probe_interval_seconds':900,'delivery_evidence_max_age_seconds':1800,'delivery_index_grace_seconds':120,'cooldown_seconds':1800,'max_attempts_per_day':3,'maintenance_override':'/etc/daemon/coverage-maintenance','excluded_actions':['Passwords','Firewall or routes','Appliance or manager restarts','Operating-system updates','Guest power changes']},'limits':['Fixed client commands do not remove administrative authority from the existing SSH keys.','Collection and queries do not submit canaries, restart agents or prove every event type.','Verification requires a source-correlated marker and a complete query; it is not endpoint-compromise attestation.']}

def write(value):
 fd,name=tempfile.mkstemp(prefix='.delivery-',dir=STATE.parent)
 try:
  os.fchmod(fd,0o640)
  with os.fdopen(fd,'w') as stream:json.dump(value,stream,indent=2);stream.flush();os.fsync(stream.fileno())
  os.replace(name,STATE)
 finally:
  if os.path.exists(name):os.unlink(name)

def main():
 with (STATE.parent/'lock').open('a') as lock:
  try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:return
  if not CONFIG.exists():
   value={'schema_version':1,'available':False,'observed_at':None,'attempted_at':time.time(),'state':'unconfigured','hosts':[],'error':'Explicit protected transport configuration has not been activated.'};write(value);print(json.dumps({'available':False,'state':'unconfigured'}));return
  try:
   cfg=load_config()
   try:previous=strict_loads(protected(STATE,1048576).read_text())
   except (OSError,ValueError):previous={}
   value=evaluate(cfg,previous)
  except Exception:value={'schema_version':1,'available':False,'observed_at':time.time(),'state':'unavailable','hosts':[],'error':'Protected delivery-provider configuration, transport or query input is unavailable.'}
  write(value);print(json.dumps({'available':value['available'],'checked':len(value.get('hosts',[])),'delivery_summary':value.get('delivery_summary',{})}))
