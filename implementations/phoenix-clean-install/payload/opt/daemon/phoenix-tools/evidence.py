"""Correlate existing inspection receipts by exact registered address; no scans."""
import time,json
from pathlib import Path
def exposure_changes(jobs,now=None):
 now=time.time() if now is None else now;seen=set();findings=[];compared=0;incomplete=0
 for j in sorted(jobs,key=lambda x:x.get('requested_at',0),reverse=True):
  r=j.get('request',{})
  if r.get('profile') not in ('ports','services'):continue
  key=(r.get('kind'),r.get('target'),r.get('profile'))
  if key in seen:continue
  seen.add(key)
  if j.get('state')!='completed' or not j.get('comparison'):incomplete+=1;continue
  compared+=1
  for address,protocol,port in j['comparison'].get('newly_observed_open',[]):
   findings.append({'job_id':j['id'],'address':address,'protocol':protocol,'port':port,'observed_at':j.get('finished_at'),'historical':not 0<=now-j.get('finished_at',0)<=86400,'summary':'Newly observed open port; review whether the change was intended.'})
 return {'findings':findings,'compared_targets':compared,'without_current_comparison':incomplete,'interpretation':'Latest receipt per target/profile. Changes are observations, not confirmed vulnerabilities. No comparison or missing coverage does not establish security. Checks older than 24 hours are historical; no automatic scans are scheduled.'}
def endpoint_evidence(addresses):
 try:d=json.loads(Path('/opt/daemon/state/phoenix/infrastructure-security-current.json').read_text())
 except (OSError,ValueError):return {'available':False,'agents':[],'sources':[],'alerts':[]}
 c=d.get('endpoint_coverage',{});n=d.get('network_coverage',{});agents=[a for a in c.get('agents',[]) if a.get('address') in addresses];ids={a['id'] for a in agents};sources=[s for s in n.get('sources',[]) if s.get('address') in addresses]
 return {'available':d.get('available') is True and 0<=time.time()-d.get('observed_at',0)<=180,'observed_at':d.get('observed_at'),'agents':agents,'sources':sources,'alerts':[a for a in c.get('recent_alerts',[]) if a.get('agent_id') in ids or any(str(a.get('location','')).startswith(s['source_directory']+'/') for s in sources)][:20]}
def bundle(job,catalog,jobs):
 addresses=set(job.get('addresses',[]))
 return {'wazuh':endpoint_evidence(addresses),'association':'Exact address match only; not proof of causation. Inventory and receipts can describe different times.','inventory_fresh':catalog.get('fresh',False),'inventory_observed_at':catalog.get('observed_at'),
  'devices':[{'name':t['name'],'address':t['address'],'environment':t['environment']} for t in catalog.get('targets',[]) if t['address'] in addresses],
  'services':[{'id':s['id'],'name':s['name'],'port':s['port'],'scheme':s['scheme']} for s in catalog.get('services',[]) if s['address'] in addresses],
  'related_diagnostics':[{'id':j['id'],'finished_at':j.get('finished_at'),'state':j.get('state'),'conclusion':j.get('conclusion'),'steps':j.get('steps',[])} for j in sorted(jobs,key=lambda x:x.get('requested_at',0),reverse=True) if j.get('id')!=job.get('id') and j.get('request',{}).get('kind')=='service' and addresses.intersection(j.get('addresses',[]))][:5],
  'missing_sources':['DNS/connection/firewall event correlation is not yet attached. Wazuh evidence is a bounded current sample, not causal attribution.']}
