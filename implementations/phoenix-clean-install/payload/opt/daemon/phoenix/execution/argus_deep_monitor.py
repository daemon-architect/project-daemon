"""Resolve existing ARGUS references into bounded, redacted structured evidence."""
import importlib.util,json,os,shlex,subprocess,sys,time
from pathlib import Path
sys.path.insert(0,'/opt/daemon/phoenix/api')
import alert_details
ROOT=Path('/opt/daemon/state/phoenix')
PROBE=r'''
import json,subprocess,re,time
from pathlib import Path
p=Path('/opt/daemon/argus/events/detections.jsonl')
with p.open('rb') as f:
 f.seek(max(0,p.stat().st_size-4*1024*1024));lines=f.read().decode(errors='replace').splitlines()
records=[]
for line in lines:
 try:records.append(json.loads(line))
 except ValueError:pass
records=records[-500:];refs={};docs=[]
fields=['@timestamp','event.kind','event.category','event.type','event.action','event.outcome','event.reason','event.module','event.dataset','event.severity','host.name','host.hostname','host.ip','host.os.name','host.os.version','host.id','observer.name','observer.hostname','observer.type','observer.product','observer.version','agent.name','agent.type','agent.version','user.name','user.domain','user.id','source.ip','source.port','source.bytes','destination.ip','destination.port','destination.bytes','network.transport','network.protocol','network.direction','network.bytes','network.community_id','network.vlan','rule.name','rule.id','rule.uuid','rule.description','rule.category','rule.action','rule.references','rule.ruleset','dns.question.name','dns.question.type','dns.answers','dns.response_code','http.request.method','http.response.status_code','http.response.body.bytes','http.version','url.scheme','url.domain','url.path','url.port','tls.version','tls.cipher','tls.server.subject','tls.server.issuer','tls.client.server_name','process.name','process.pid','process.executable','process.parent.name','file.path','file.name','file.hash','log.file.path','log.level','suricata.eve.alert.signature','suricata.eve.alert.category','suricata.eve.alert.severity','suricata.eve.alert.action','suricata.eve.flow_id','suricata.eve.http.hostname','suricata.eve.http.url','suricata.eve.dns','response.action','response.reason']
for e in records:
 ref=e.get('data',{}).get('evidence',{});index=ref.get('index','');docid=ref.get('document_id','')
 if not re.fullmatch(r'(?:\.ds-)?logs-[A-Za-z0-9_.-]+',index) or not isinstance(docid,str) or len(docid)>250:continue
 key=(index,docid)
 if key in refs:continue
 refs[key]=e.get('event_id');docs.append({'_index':index,'_id':docid,'_source':fields})
events={};missing=0
for start in range(0,len(docs),100):
 q=subprocess.run(['curl','--silent','--show-error','--fail-with-body','--max-time','25','--cacert','/etc/pki/tls/certs/intca.crt','--resolve','argus-01:9200:127.0.0.1','-K','/opt/so/conf/elasticsearch/curl.config','https://argus-01:9200/_mget','-H','Content-Type: application/json','-X','POST','--data-binary','@-'],input=json.dumps({'docs':docs[start:start+100]}),capture_output=True,text=True,timeout=30)
 if q.returncode:raise RuntimeError('Existing ARGUS original-event lookup unavailable')
 data=json.loads(q.stdout)
 if 'error' in data:raise RuntimeError('ARGUS event backend rejected the read-only lookup')
 for hit in data.get('docs',[]):
  if 'error' in hit:raise RuntimeError('ARGUS rejected a structured evidence lookup')
  eventid=refs.get((hit.get('_index'),hit.get('_id')))
  if hit.get('found') and eventid:
   src=hit.get('_source') or {};src=json.loads(json.dumps(src)[:100000]) if len(json.dumps(src))<=100000 else {'event':{'reason':'Original record exceeds evidence size limit'}}
   events[eventid]={'original':src,'index':hit['_index'],'document_id':hit['_id'],'retrieved_at':time.time()}
  else:missing+=1
print(json.dumps({'available':True,'observed_at':time.time(),'references_requested':len(docs),'references_found':len(events),'references_unavailable':missing,'events':events,'scope':'Structured metadata from existing ARGUS detection references; no raw event text or packet payload collection','evidence_mode':'structured-fields','limits':['Latest 500 normalized references; last 4 MiB of the reference file','Read-only exact-ID lookups; no source packet capture or production response change','Structured fields only; raw messages, event.original, packet payloads, credentials, headers, bodies and command arguments are excluded']}))
'''
def main():
 ROOT.mkdir(exist_ok=True)
 try:
  spec=importlib.util.spec_from_file_location('bridge','/opt/daemon/scripts/daemon-argus-detection-bridge.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
  p=subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=5','-o','StrictHostKeyChecking=yes',m.ARGUS,'python3 -c '+shlex.quote(PROBE)],capture_output=True,text=True,timeout=170)
  if p.returncode:raise RuntimeError('ARGUS enrichment transport unavailable')
  data=alert_details.redact(json.loads(p.stdout));data['records_with_original_text']=0
 except Exception:
  try:data=json.loads((ROOT/'argus-deep-current.json').read_text())
  except (OSError,ValueError):data={'events':{}}
  data.update(available=False,attempted_at=time.time(),error='ARGUS deep-evidence collection unavailable; previous evidence retained')
 tmp=ROOT/'argus-deep-current.tmp';tmp.write_text(json.dumps(data));tmp.chmod(0o640);os.replace(tmp,ROOT/'argus-deep-current.json')
if __name__=='__main__':main()
