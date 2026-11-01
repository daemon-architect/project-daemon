"""Allowlisted migration observations for the existing forced SSH observer."""
import json,time
from pathlib import Path

def collect():
 out={'observed_at':time.time(),'available':False}
 try:
  from truenas_api_client import Client
  with Client(log_py_exceptions=False) as c:
   rows=c.call('replication.query',[['name','^','Arrakis encrypted recovery copy']])
   if not rows:raise ValueError('Expected migration task missing')
   task=next(x for x in rows if x['id']==2);pool=c.call('pool.query',[['name','=','caladan']])[0]
   ds=c.call('pool.dataset.query',[['id','=','caladan/enterprise/arrakis-recovery']])[0]
   state=task['state'];progress=state.get('progress') or {}
   production=len(rows)==8 and all(len(x.get('source_datasets',[]))==1 and x['source_datasets'][0].startswith('Datastore00/encrypted/') for x in rows)
   out['recovery_phase']='production_recovery' if production else 'historical_or_unverified'
   out['progress_scope']='native current recovery task' if production else 'historical migration estimate'
   states=[x['state'].get('state','UNKNOWN') for x in rows]
   overall='ERROR' if any(x in ['ERROR','FAILED','ABORTED','HOLD'] for x in states) else 'RUNNING' if 'RUNNING' in states else 'FINISHED' if all(x=='FINISHED' for x in states) else 'WAITING'
   out['tasks']=[{'id':x['id'],'name':x['name'],'state':x['state'].get('state','UNKNOWN'),'progress':{k:v for k,v in (x['state'].get('progress') or {}).items() if k in ['dataset','snapshot','bytes_sent','bytes_total','snapshots_sent','snapshots_total']}} for x in rows]
   out.update(available=True,task_id=task['id'],task_state=overall,pool_healthy=bool(pool['healthy'] and pool['status']=='ONLINE'),destination_available_bytes=int(ds['available']['parsed']),destination_used_bytes=int(ds['used']['parsed']),encrypted=ds['encrypted'],locked=ds['locked'],progress={k:progress[k] for k in ['dataset','snapshot','bytes_sent','bytes_total','snapshots_sent','snapshots_total'] if k in progress})
  try:
   g=json.loads(Path('/var/run/daemon-arrakis-replication-guard.json').read_text())
   out['guard']={k:g[k] for k in ['checked_at','state','reasons','actions'] if k in g}
  except (OSError,ValueError):out['guard']={'state':'unavailable'}
  try:
   v=json.loads(Path('/var/run/daemon-arrakis-verification.json').read_text())
   out['verification']={k:v[k] for k in ['observed_at','state','datasets','cutover_approved','scope','scheduled_recovery','phase','baseline_snapshot','verification_mode','reason_code','error_type'] if k in v}
  except (OSError,ValueError):out['verification']={'state':'unavailable','observed_at':0}
 except Exception:out['reason']='Migration observation unavailable; do not assume the backup is healthy.'
 return out
