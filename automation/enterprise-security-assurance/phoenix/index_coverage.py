"""Bounded local read-only index aggregates. No raw events or credentials exported."""
import json,ssl,time,urllib.request
from pathlib import Path
CACHE=Path('/var/ossec/var/run/daemon-index-coverage.json')
def collect():
 now=time.time()
 try:
  old=json.loads(CACHE.read_text())
  if old.get('schema')==2 and 0<=now-old.get('observed_at',0)<300:return old
 except (OSError,ValueError):pass
 try:
  ctx=ssl.create_default_context(cafile='/etc/wazuh-indexer/certs/root-ca.pem')
  # Fixed loopback endpoint; validate the indexer CA, no network-discovered host.
  ctx.check_hostname=False
  ctx.load_cert_chain('/etc/wazuh-indexer/certs/admin.pem','/etc/wazuh-indexer/certs/admin-key.pem')
  query={'size':0,'timeout':'5s','query':{'range':{'timestamp':{'gte':'now-24h'}}},'aggs':{'agents':{'terms':{'field':'agent.id','size':100},'aggs':{'latest':{'max':{'field':'timestamp'}}}}}}
  directories={'Arrakis':'arrakis.cx137.localdomain','Caladan':'caladan','RelayX':'RelayX','Argus-01':'argus-01'}
  query['aggs']['sources']={'filters':{'filters':{name:{'prefix':{'location':'/var/log/remote/'+directory+'/'}} for name,directory in directories.items()}},'aggs':{'latest':{'max':{'field':'timestamp'}}}}
  request=urllib.request.Request('https://127.0.0.1:9200/wazuh-alerts-*/_search',data=json.dumps(query).encode(),headers={'Content-Type':'application/json'})
  with urllib.request.urlopen(request,context=ctx,timeout=7) as response:v=json.load(response)
  assert not v.get('timed_out') and v.get('_shards',{}).get('failed',0)==0
  out={'available':True,'observed_at':now,'window_hours':24,'agents':[{'id':str(x['key']),'alerts':x['doc_count'],'latest':x['latest'].get('value_as_string')} for x in v.get('aggregations',{}).get('agents',{}).get('buckets',[])],'limits':['Indexed alert counts are not all collected logs.','No alerts in this window does not prove failed collection.','Appliance attribution uses the fixed source-file prefix, not the shared LOG agent identity.']}
  out['schema']=2
  out['sources']=[{'name':name,'alerts':x['doc_count'],'latest':x['latest'].get('value_as_string')} for name,x in v.get('aggregations',{}).get('sources',{}).get('buckets',{}).items()]
 except Exception:out={'available':False,'observed_at':now,'agents':[],'error':'Local indexed-alert verification unavailable'}
 tmp=CACHE.with_suffix('.tmp');tmp.write_text(json.dumps(out));tmp.chmod(0o600);tmp.replace(CACHE)
 return out
