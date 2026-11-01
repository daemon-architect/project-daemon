#!/usr/bin/python3
"""Recurring read-only functional checks with bounded, credential-free receipts."""
import concurrent.futures,fcntl,json,math,os,pathlib,runpy,socket,ssl,subprocess,time,urllib.error,urllib.request
CONFIG=pathlib.Path('/etc/daemon/functional-assurance.json')
OUTPUT=pathlib.Path('/opt/daemon/state/phoenix/functional-health-current.json')
PRIVATE=pathlib.Path('/var/lib/daemon/functional-assurance')
LIB=pathlib.Path('/usr/local/lib/daemon/functional_probe.py')
def fresh(value,now,maximum):
 stamp=value.get('observed_at');return value.get('available') is True and type(stamp) in [int,float] and math.isfinite(stamp) and 0<=now-stamp<=maximum

def row(identifier,name,state,detail,**facts):return {'id':identifier,'name':name,'state':state,'detail':detail,'facts':facts}
def receipt(path,maximum=2*1024*1024):
 p=pathlib.Path(path);s=p.lstat();assert p.is_file() and not p.is_symlink() and s.st_uid==0 and not s.st_mode&0o022 and s.st_size<=maximum;return json.loads(p.read_text())

def delivery_checks(value,now,required):
 if not fresh(value,now,900):return [row('so-delivery','Security Onion source delivery','unavailable','Delivery query evidence is missing, invalid or stale.')]
 hosts={x.get('name'):x for x in value.get('hosts',[]) if isinstance(x,dict)};out=[]
 for name in required:
  host=hosts.get(name,{});d=host.get('delivery',{});stamp=d.get('last_verified_at');verified=type(stamp) in [int,float] and math.isfinite(stamp) and 0<=now-stamp<=1800
  if d.get('state')=='verified' and d.get('source_identity_matched') is True and d.get('partial') is False and verified:state='pass';detail='Correlated source marker and identity were verified in the Security Onion index.'
  elif d.get('state')=='pending' and type(d.get('index_grace_seconds_remaining')) in [int,float] and 0<d['index_grace_seconds_remaining']<=120:state='pending';detail='A new source marker is inside the normal indexing grace period.'
  else:state='fail';detail='Current source-to-index delivery is not verified; inspect the existing delivery collector.'
  out.append(row('so-'+name.lower(),name+' → Security Onion',state,detail,last_verified_at=stamp if verified else None,partial=d.get('partial') is True))
 return out

def wazuh_checks(value,now,expected=None):
 if not fresh(value,now,600):return [row('wazuh-source','Wazuh collection and index','unavailable','Manager observations are unavailable or stale.')]
 out=[];coverage=value.get('endpoint_coverage',{})
 if not fresh(coverage,now,600):out.append(row('wazuh-agents','Wazuh agent collectors','unavailable','Current collector counters are unavailable.'))
 else:
  agents=[x for x in coverage.get('agents',[]) if expected is None or x.get('name') in expected];bad=list(set(expected or [])-{x.get('name') for x in agents})
  for agent in agents:
   logs=agent.get('log_collection',{});valid=fresh(logs,now,600) and str(agent.get('status','')).lower().startswith('active') and type(logs.get('files')) is int and logs['files']>0 and type(logs.get('interval_drops')) is int and logs['interval_drops']==0
   if not valid:bad.append(agent.get('name','Unknown'))
  out.append(row('wazuh-agents','Wazuh agent collectors','pass' if agents and not bad else 'fail','Active agent collection and current-interval drop counters checked; historical drop totals are not treated as current loss.',checked_agents=len(agents),affected=bad))
 index=value.get('index_coverage',{});latest=[]
 if fresh(index,now,600):
  from datetime import datetime
  for item in index.get('agents',[])+index.get('sources',[]):
   try:
    instant=datetime.fromisoformat(item['latest'].replace('Z','+00:00'));assert instant.tzinfo is not None;at=instant.timestamp()
    if math.isfinite(at) and 0<=now-at:latest.append(at)
   except (KeyError,ValueError,TypeError,AttributeError,AssertionError):pass
 at=max(latest) if latest else None;out.append(row('wazuh-index','Wazuh indexed activity','pass' if at and now-at<=1800 else 'unavailable','Recent indexed alerts verify global backend activity. This does not prove an independent marker from every agent.',last_indexed_at=at))
 return out

def dns_check(item):
 began=time.monotonic()
 try:
  p=subprocess.run(['getent','ahostsv4',item['hostname']],capture_output=True,text=True,timeout=6);answers={x.split()[0] for x in p.stdout.splitlines() if x.strip()};expected=set(item['expected_ipv4']);good=p.returncode==0 and answers==expected
  return row('dns-'+item['id'],item['name']+' DNS','pass' if good else 'fail','Controller resolver returned the configured address set.' if good else 'Resolution failed or differs from the configured address set.',duration_ms=round((time.monotonic()-began)*1000),address_set_matches=good)
 except Exception as error:return row('dns-'+item['id'],item['name']+' DNS','unavailable','Resolver check could not complete.',error_type=type(error).__name__)

def https_check(item,ca):
 began=time.monotonic()
 try:
  from urllib.parse import urlsplit
  url=urlsplit(item['url']);assert url.scheme=='https' and url.hostname and not url.username and not url.password and not url.fragment;assert all(type(c) is int and 200<=c<400 for c in item.get('accepted_status',[200]))
  context=ssl.create_default_context(cafile=ca);context.minimum_version=ssl.TLSVersion.TLSv1_2
  class NoRedirect(urllib.request.HTTPRedirectHandler):
   def redirect_request(self,*args):return None
  opener=urllib.request.build_opener(urllib.request.HTTPSHandler(context=context),NoRedirect())
  try:
   with opener.open(item['url'],timeout=8) as response:status=response.status;body=response.read(65537)
  except urllib.error.HTTPError as error:
   status=error.code;body=error.read(65537)
  assert len(body)<=65536 and status in item.get('accepted_status',[200])
  if item.get('json_field'):
   value=json.loads(body);field=item['json_field'];assert field in value
   if item.get('json_type')=='boolean':assert type(value[field]) is bool
   if 'json_value' in item:assert value[field]==item['json_value']
  return row('https-'+item['id'],item['name'],'pass','Hostname, trusted certificate and expected response contract verified.',http_status=status,duration_ms=round((time.monotonic()-began)*1000))
 except Exception as error:return row('https-'+item['id'],item['name'],'fail','Trusted HTTPS or the expected response contract failed.',error_type=type(error).__name__,duration_ms=round((time.monotonic()-began)*1000))

def media_checks(cfg):
 try:ns=runpy.run_path('/usr/local/sbin/daemon-autonomy-observer',run_name='functional_read_only');targets={x['name']:x for x in receipt('/etc/daemon/autonomy-targets.json')};source=LIB.read_text()
 except Exception as error:return [row('app-'+t['role'],t['name']+' applications','unavailable','Protected application-probe prerequisites unavailable.',error_type=type(error).__name__) for t in cfg['media_targets']]
 def one(target):
  try:
   code="import json\nnamespace={'__name__':'functional_guest_probe'}\nexec(compile("+repr(source)+",'functional_probe.py','exec'),namespace)\nprint(json.dumps(namespace['main']("+repr(target['role'])+")))";value=ns['collect'](targets[target['name']],code)
   if not fresh(value,time.time(),120) or not isinstance(value.get('checks'),list) or not value['checks']:raise ValueError('Invalid guest receipt')
   return [{**x,'host':target['name']} for x in value['checks']]
  except Exception as error:return [row('app-'+target['role'],target['name']+' applications','unavailable','Read-only application probe unavailable; other hosts remain independently checked.',error_type=type(error).__name__)]
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:return [x for checks in pool.map(one,cfg['media_targets']) for x in checks]

def evaluate(cfg):
 now=time.time();checks=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
  futures=[pool.submit(dns_check,x) for x in cfg['dns']]+[pool.submit(https_check,x,cfg['root_ca']) for x in cfg['https']];checks.extend(f.result() for f in futures)
 for name,fn,args in [('delivery',delivery_checks,(cfg['delivery_hosts'],)),('wazuh',wazuh_checks,(cfg.get('wazuh_agent_names'),))]:
  try:value=receipt(cfg['receipts'][name]);checks.extend(fn(value,now,*args))
  except Exception as error:checks.append(row(name,name.title()+' evidence','unavailable','Protected source receipt unavailable or invalid.',error_type=type(error).__name__))
 checks.extend(media_checks(cfg));states=[x['state'] for x in checks];state='attention' if any(x in ['fail','unavailable'] for x in states) else 'checking' if 'pending' in states else 'healthy'
 return {'schema_version':1,'available':True,'observed_at':time.time(),'state':state,'cadence_seconds':180,'checks':checks,'scope':'Configured Enterprise DNS, trusted HTTPS, authenticated application readiness, source-correlated Security Onion delivery, Wazuh collector health and recent global index activity.','limits':['Resolver checks originate on CTRL; external client connectivity is separate.','No content request, download, import or playback was initiated.','Security Onion has per-source markers; Wazuh global index activity is not a per-agent delivery marker.','Functional readiness does not clear integrity findings or prove a malware-free system.']}

def main():
 PRIVATE.mkdir(mode=0o700,parents=True,exist_ok=True)
 with (PRIVATE/'lock').open('a') as lock:
  try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:return
  try:value=evaluate(receipt(CONFIG,65536))
  except Exception as error:value={'schema_version':1,'available':False,'observed_at':time.time(),'state':'unavailable','checks':[],'error_type':type(error).__name__,'scope':'Collector failed before completing its configured checks.'}
  tmp=OUTPUT.with_suffix('.functional-pending');tmp.write_text(json.dumps(value,indent=2));tmp.chmod(0o644);tmp.replace(OUTPUT);print(json.dumps({'state':value['state'],'checks':len(value['checks'])}))
if __name__=='__main__':main()
