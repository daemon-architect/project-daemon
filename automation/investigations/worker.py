#!/usr/bin/python3
"""Read-only, bounded IOC investigation worker. No containment or model inference."""
import hashlib,importlib.util,ipaddress,json,pathlib,shlex,subprocess,time,fcntl
ROOT=pathlib.Path('/var/lib/phoenix-model')
PROBE=r'''
import json,subprocess,sys
v=json.load(sys.stdin)
q=v['query']
r=subprocess.run(['curl','--silent','--show-error','--fail','--max-time','25','--cacert','/etc/pki/tls/certs/intca.crt','--resolve','argus-01:9200:127.0.0.1','-K','/opt/so/conf/elasticsearch/curl.config','https://argus-01:9200/logs-*/_search','-H','Content-Type: application/json','-X','POST','--data-binary','@-'],input=json.dumps(q),capture_output=True,text=True,timeout=30)
if r.returncode:raise SystemExit(1)
d=json.loads(r.stdout)
if d.get('error') or d.get('timed_out') or d.get('_shards',{}).get('failed',0):raise SystemExit(2)
print(json.dumps(d))
'''
FIELDS=['@timestamp','event.dataset','event.category','event.action','event.outcome','event.severity','source.ip','source.port','destination.ip','destination.port','network.community_id','network.transport','rule.name','rule.id','dns.question.name','dns.answers.data','dns.response_code','process.name','process.parent.name','file.hash.sha256','host.name']
def read(p):
 try:
  if p.stat().st_size>12*1024**2:return {}
  return json.loads(p.read_text())
 except (OSError,ValueError):return {}
def atomic(p,d):
 tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(d,separators=(',',':')));tmp.chmod(0o640);tmp.replace(p)
def scope(c):
 # Scope to the exact triggering flow or endpoint; never search a destination alone.
 s=str(ipaddress.ip_address(c['source']));d=c.get('destination')
 if d:
  d=str(ipaddress.ip_address(d))
  return {'bool':{'should':[{'bool':{'filter':[{'term':{'source.ip':s}},{'term':{'destination.ip':d}}]}},{'bool':{'filter':[{'term':{'source.ip':d}},{'term':{'destination.ip':s}}]}},{'term':{'host.ip':s}},{'bool':{'filter':[{'term':{'source.ip':s}},{'term':{'event.dataset':'zeek.dns'}}]}}],'minimum_should_match':1}}
 return {'bool':{'should':[{'term':{'host.ip':s}},{'term':{'source.ip':s}}],'minimum_should_match':1}}
def query(c):
 return {'size':150,'timeout':'15s','track_total_hits':True,'sort':[{'@timestamp':'desc'}],'_source':FIELDS,'query':{'bool':{'filter':[{'range':{'@timestamp':{'gte':int((c['first_seen']-900)*1000),'lte':int((c['last_seen']+900)*1000),'format':'epoch_millis'}}},scope(c)]}},'aggs':{'datasets':{'terms':{'field':'event.dataset','size':30}}}}
def family(c):
 t=' '.join(c.get('titles',[])).lower()
 if any(x in t for x in ['malware','backdoor','trojan','command and control','c2','ransom']):return 'Malware / command-and-control'
 if any(x in t for x in ['dns','domain','dga','nxdomain']):return 'DNS investigation'
 if any(x in t for x in ['login','authentication','brute','logon','password']):return 'Authentication investigation'
 return 'Network / endpoint investigation'
def assess(c,d,now):
 hits=d.get('hits',{}).get('hits',[]);datasets=d.get('aggregations',{}).get('datasets',{}).get('buckets',[])
 total=d.get('hits',{}).get('total',{});count=total.get('value',0) if isinstance(total,dict) else total
 dns=sum(1 for h in hits if h.get('_source',{}).get('dns'))
 endpoint=sum(1 for h in hits if h.get('_source',{}).get('process') or h.get('_source',{}).get('file'))
 alerts=sum(1 for h in hits if h.get('_source',{}).get('rule',{}).get('name'))
 trunc=count>len(hits) or isinstance(total,dict) and total.get('relation')!='eq'
 seed_count=len(c.get('alerts',[]))
 observations=[]
 for h in hits[:30]:
  e=h.get('_source',{});observations.append({'time':e.get('@timestamp'),'dataset':e.get('event',{}).get('dataset'),'action':e.get('event',{}).get('action'),'rule':e.get('rule',{}).get('name'),'process':e.get('process',{}).get('name'),'parent_process':e.get('process',{}).get('parent',{}).get('name'),'dns':e.get('dns',{}).get('question',{}).get('name'),'source':e.get('source',{}).get('ip'),'destination':e.get('destination',{}).get('ip'),'index':h.get('_index'),'document_id':h.get('_id')})
 checks=[{'name':'Historical exact-flow / source-endpoint search','status':'completed','records':len(hits)},{'name':'DNS context collection','status':'collected' if dns else 'not_observed','records':dns},{'name':'Endpoint process/file context','status':'collected' if endpoint else 'coverage_gap','records':endpoint}]
 p=family(c)
 if p=='Malware / command-and-control':
  checks.append({'name':'Malware trigger preservation and related-alert search','status':'review_required','records':seed_count+alerts})
 elif p=='DNS investigation':
  nx=sum(h.get('_source',{}).get('dns',{}).get('response_code') in ['NXDOMAIN',3] for h in hits)
  checks.append({'name':'DNS negative-response evidence (not a DGA verdict)','status':'observed' if nx else 'not_observed','records':nx})
 elif p=='Authentication investigation':
  failures=sum(h.get('_source',{}).get('event',{}).get('outcome')=='failure' for h in hits)
  checks.append({'name':'Related failure-outcome evidence (not proof of credential theft)','status':'observed' if failures else 'not_observed','records':failures})
 else:
  blocked=sum(h.get('_source',{}).get('event',{}).get('action') in ['blocked','drop','deny','denied'] for h in hits)
  checks.append({'name':'Recorded enforcement actions (not inferred containment)','status':'observed' if blocked else 'not_observed','records':blocked})
 fingerprint=hashlib.sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()
 return {'case_id':c['id'],'playbook':family(c),'version':1,'completed_at':now,'status':'review_required' if alerts else 'inconclusive','summary':f'Collected {len(hits)} related records from {len(datasets)} datasets; {alerts} alert records, {dns} DNS records, and {endpoint} process/file records. '+('Alert evidence requires review; compromise is not established.' if alerts else 'No additional named alert in this bounded result; this does not establish safety.'),'checks':checks,'related_events':observations,'trigger_alerts':seed_count, 'records':len(hits),'total_matches':count,'truncated':trunc,'datasets':[{'name':x['key'],'count':x['doc_count']} for x in datasets],'evidence_sha256':fingerprint,'limits':['Read-only structured records; no packet payload or live endpoint acquisition.','Shared addresses and forwarded events do not prove independent corroboration.','No external reputation lookup or automatic containment.','Wazuh evidence remains the existing case sample; no exhaustive Wazuh historical search.']+(['Result truncated at 150 records.'] if trunc else [])}
def run():
 ROOT.mkdir(exist_ok=True);lock=(ROOT/'ioc-worker.lock').open('w')
 try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 except BlockingIOError:return
 now=time.time();model=read(ROOT/'cases.json');old=read(ROOT/'ioc-results.json');results=old.get('results',{})
 if not -5<=now-model.get('observed_at',0)<=600:raise RuntimeError('Fresh investigation seed unavailable')
 spec=importlib.util.spec_from_file_location('bridge','/opt/daemon/scripts/daemon-argus-detection-bridge.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 evidence=ROOT/'ioc-evidence';evidence.mkdir(exist_ok=True,mode=0o750)
 attempted=0
 for c in sorted(model.get('cases',[]),key=lambda c:results.get(c['id'],{}).get('attempted_at',0)):
  if attempted>=6:break
  if 'enterprise' not in c.get('environments',[]):continue
  prior=results.get(c['id'],{})
  if now-prior.get('attempted_at',0)<1800:continue
  attempted+=1
  try:
   q=query(c)
   r=subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=5','-o','StrictHostKeyChecking=yes',m.ARGUS,'python3 -c '+shlex.quote(PROBE)],input=json.dumps({'query':q}),capture_output=True,text=True,timeout=40)
   if r.returncode:raise RuntimeError('Evidence backend unavailable')
   if len(r.stdout)>4*1024**2:raise RuntimeError('Evidence budget exceeded')
   d=json.loads(r.stdout);result=assess(c,d,time.time());result['attempted_at']=now
   atomic(evidence/(c['id']+'.json'),{'trigger':c,'query':q,'response':d,'result':result})
  except Exception:
   result={'case_id':c['id'],'playbook':family(c),'status':'collection_failed','attempted_at':now,'summary':'Evidence collection failed; no safety conclusion is possible. Automatic retry follows.','checks':[],'limits':['Previous evidence, if present, is retained.']}
  results[c['id']]=result
  atomic(ROOT/'ioc-results.json',{'observed_at':time.time(),'results':results})
 # Bounded 7-day evidence retention, independent of original source retention.
 results={k:v for k,v in results.items() if now-v.get('attempted_at',0)<7*86400}
 for p in evidence.glob('*.json'):
  if now-p.stat().st_mtime>7*86400:p.unlink()
 atomic(ROOT/'ioc-results.json',{'observed_at':time.time(),'results':results})
 print(json.dumps({'attempted':attempted,'retained_results':len(results),'failures':sum(v.get('status')=='collection_failed' for v in results.values())}))
if __name__=='__main__':run()
