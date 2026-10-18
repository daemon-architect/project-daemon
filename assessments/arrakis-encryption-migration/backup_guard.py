"""Stop only this migration's native job on unsafe destination health/headroom.
Runs locally on Caladan through a hash-pinned native cron entry. Never deletes data,
restarts jobs, switches shares, unlocks datasets, or touches another replication.
"""
import json,os,syslog,time
from pathlib import Path
from truenas_api_client import Client
NAME='Arrakis encrypted recovery copy'
DATASET='caladan/enterprise/arrakis-recovery'
MIN_FREE=2*1024**4
receipt={'checked_at':time.time(),'task_name':NAME,'minimum_free_bytes':MIN_FREE,'actions':[]}
try:
 with Client(log_py_exceptions=False) as c:
  tasks=c.call('replication.query',[['name','=',NAME]])
  assert len(tasks)==1,'Expected exactly one migration task'
  task=tasks[0];pool=c.call('pool.query',[['name','=','caladan']])[0]
  ds=c.call('pool.dataset.query',[['id','=',DATASET]])[0]
  reasons=[]
  if not pool['healthy'] or pool['status']!='ONLINE':reasons.append('destination_pool_unhealthy')
  if int(ds['available']['parsed'])<MIN_FREE:reasons.append('destination_headroom_below_threshold')
  if not ds['encrypted'] or ds['locked']:reasons.append('destination_encryption_unavailable')
  receipt.update(destination_available_bytes=int(ds['available']['parsed']),pool_healthy=pool['healthy'],task_state=task['state'].get('state'),reasons=reasons)
  if reasons:
   for job in c.call('core.get_jobs',[['method','=','replication.run']]):
    if job['state'] in ('WAITING','RUNNING') and job['arguments'] and job['arguments'][0]==task['id']:
     c.call('core.job_abort',job['id']);receipt['actions'].append({'action':'abort_replication','job_id':job['id']})
   syslog.syslog(syslog.LOG_ERR,'DAEMON Arrakis recovery backup guard: '+','.join(reasons))
  receipt['state']='stopped_or_blocked' if reasons else 'healthy'
except Exception as e:
 receipt.update(state='guard_error',error_type=type(e).__name__)
 syslog.syslog(syslog.LOG_ERR,'DAEMON Arrakis recovery backup guard could not verify safety: '+type(e).__name__)
os.umask(0o077)
p=Path('/var/run/daemon-arrakis-replication-guard.json');tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(receipt,indent=2)+'\n');tmp.chmod(0o600);os.replace(tmp,p)
