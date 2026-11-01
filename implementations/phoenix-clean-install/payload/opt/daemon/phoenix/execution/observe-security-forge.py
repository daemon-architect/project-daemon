import json,subprocess,time
from pathlib import Path
ROOT=Path('/var/lib/daemon/lab-security')
def read(name):
 try:return json.loads((ROOT/name).read_text())
 except Exception:return {'status':'unavailable'}
resources=json.loads(subprocess.check_output(['pvesh','get','/cluster/resources','--type','vm','--output-format','json']))
guests={g['vmid']:g for g in resources}
result={'available':True,'observed_at':time.time(),'environment':'lab','source':'Dedicated sandbox Wazuh; Forge guest-agent transport','production_forwarding':False,'build':read('build-state.json'),'appliance_build':read('wazuh-build-state.json'),'containment':read('containment-verification.json'),'platform':{'status':'not-ready','vmid':670},'alerts':[],'agents':[]}
probe=r'''import json,subprocess,collections
from pathlib import Path
services={s:subprocess.run(['systemctl','is-active','--quiet',s]).returncode==0 for s in ('wazuh-manager','wazuh-indexer','wazuh-dashboard','filebeat')}
import gzip
root=Path('/var/ossec/logs/alerts');alerts=[];recent=collections.deque(maxlen=50);archive_limited=False
files=sorted([p for p in root.rglob('*') if p.is_file() and not p.is_symlink() and (p.name.endswith('.json') or p.name.endswith('.json.gz')) and p.stat().st_size>0],key=lambda p:p.stat().st_mtime,reverse=True)[:4]
for p in reversed(files):
 opener=gzip.open if p.name.endswith('.gz') else open
 total=0
 with opener(p,'rt',errors='replace') as f:
  for line in f:
   total+=len(line)
   if total>32*1024*1024:archive_limited=True;break
   recent.append(line)
for line in recent:
  try:
   a=json.loads(line);r=a.get('rule',{});agent=a.get('agent',{});labels=agent.get('labels',{});bridge=(a.get('data',{}) or {}).get('daemon',{})
   alerts.append({'timestamp':a.get('timestamp'),'rule_id':str(r.get('id',''))[:32],'level':r.get('level'),'description':str(r.get('description',''))[:240],'agent_id':str(agent.get('id',''))[:32],'hostname':str(bridge.get('hostname') or agent.get('name',''))[:100],'environment':'lab','scenario':str(bridge.get('compartment') or labels.get('scenario','sandbox-01'))[:80], 'origin_vmid':bridge.get('vmid'), 'collection_transport':bridge.get('transport'), 'source_timestamp_us':bridge.get('source_time_us'),
    'id':str(a.get('id',''))[:100], 'reporting_sensor':str(a.get('manager',{}).get('name',''))[:100],
    'agent_ip':str(agent.get('ip',''))[:80], 'location':str(a.get('location',''))[:240],
    'decoder':a.get('decoder',{}), 'rule_groups':r.get('groups',[]), 'mitre':r.get('mitre',{}),
    'rule_context':{k:r[k] for k in ('firedtimes','frequency','timeframe','pci_dss','gdpr','hipaa','nist_800_53') if k in r},
    'log_excerpt':str(bridge.get('message') or a.get('full_log',''))[:8192],
    'observed_fields':{k:v for k,v in (a.get('data',{}) or {}).items() if k in ('srcip','dstip','srcport','dstport','srcuser','dstuser','protocol','action','status','url','command','win','audit','integration','daemon')},
    'response_action':None})
  except Exception:pass
p=subprocess.run(['/var/ossec/bin/agent_control','-l'],capture_output=True,text=True,timeout=10)
# Only public enrollment summaries; never client keys or raw event payloads.
agents=[line.strip()[:240] for line in p.stdout.splitlines() if 'ID:' in line and 'ID: 000,' not in line]
print(json.dumps({'services':services,'alerts':alerts,'agents':agents,'ready':all(services.values()),'archive_limited':archive_limited}))
'''
g=guests.get(670)
if g and g.get('name')=='RANGE-LAB-WAZUH01' and not g.get('template') and g.get('status')=='running':
 try:
  p=subprocess.run(['qm','guest','exec','670','--timeout','20','--','python3','-c',probe],capture_output=True,text=True,timeout=25);d=json.loads(p.stdout)
  if d.get('exitcode') or not d.get('exited'):raise ValueError('Probe unavailable')
  evidence=json.loads(d['out-data']);result['platform'].update(status='ready' if evidence['ready'] else 'degraded',services=evidence['services']);result['alerts']=evidence['alerts'];result['agents']=evidence['agents'];result['archive_limited']=evidence.get('archive_limited',False)
 except Exception:result['platform']['status']='agent-unavailable'
print(json.dumps(result))
