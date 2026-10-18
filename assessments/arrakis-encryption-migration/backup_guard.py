"""Stop only this migration's resumable receive on unsafe destination health/headroom.
Runs locally on Caladan through a hash-pinned native cron entry. Never deletes data,
restarts jobs, switches shares, unlocks datasets, or touches another replication.
"""
import json,os,syslog,time,signal
from pathlib import Path
from truenas_api_client import Client
NAME='Arrakis encrypted recovery copy'
DATASET='caladan/enterprise/arrakis-recovery'
MIN_FREE=2*1024**4
def receiver_matches(argv):
 return len(argv)>2 and os.path.basename(argv[0])=='zfs' and argv[1] in ('recv','receive') and '-s' in argv and argv[-1].startswith(DATASET+'/production/')
def stop_receivers():
 stopped=[]
 for p in Path('/proc').iterdir():
  if not p.name.isdigit():continue
  try:
   argv=[x for x in (p/'cmdline').read_bytes().decode().split('\0') if x]
   if not receiver_matches(argv):continue
   fd=os.pidfd_open(int(p.name))
   try:
    argv=[x for x in (p/'cmdline').read_bytes().decode().split('\0') if x]
    if receiver_matches(argv):signal.pidfd_send_signal(fd,signal.SIGTERM);stopped.append(int(p.name))
   finally:os.close(fd)
  except (OSError,UnicodeError):continue
 return stopped
receipt={'checked_at':time.time(),'task_name':NAME,'minimum_free_bytes':MIN_FREE,'actions':[]}
try:
 with Client(log_py_exceptions=False) as c:
  tasks=c.call('replication.query',[['name','^',NAME]])
  assert tasks,'Expected migration tasks missing'
  task=tasks[0];pool=c.call('pool.query',[['name','=','caladan']])[0]
  ds=c.call('pool.dataset.query',[['id','=',DATASET]])[0]
  reasons=[]
  if any(x['state'].get('state') in ['ERROR','FAILED','ABORTED','HOLD'] for x in tasks):reasons.append('replication_failed_or_blocked')
  if not pool['healthy'] or pool['status']!='ONLINE':reasons.append('destination_pool_unhealthy')
  if int(ds['available']['parsed'])<MIN_FREE:reasons.append('destination_headroom_below_threshold')
  if not ds['encrypted'] or ds['locked']:reasons.append('destination_encryption_unavailable')
  receipt.update(destination_available_bytes=int(ds['available']['parsed']),pool_healthy=pool['healthy'],task_state=task['state'].get('state'),task_states={str(x['id']):x['state'].get('state') for x in tasks},reasons=reasons)
  if reasons:
   if any(r!='replication_failed_or_blocked' for r in reasons):
    # Native replication.run is not abortable through core.job_abort in this release.
    # Prevent new runs; request termination only of this migration's resumable receiver.
    for migration_task in tasks:
     if migration_task.get('enabled',True):c.call('replication.update',migration_task['id'],{'enabled':False})
     receipt['actions'].append({'action':'disable_migration_task','task_id':migration_task['id']})
    receipt['actions'].append({'action':'terminate_resumable_migration_receive','pids':stop_receivers()})
   syslog.syslog(syslog.LOG_ERR,'DAEMON Arrakis recovery backup guard: '+','.join(reasons))
  receipt['state']='stopped_or_blocked' if reasons else 'healthy'
except Exception as e:
 receipt.update(state='guard_error',error_type=type(e).__name__)
 syslog.syslog(syslog.LOG_ERR,'DAEMON Arrakis recovery backup guard could not verify safety: '+type(e).__name__)
os.umask(0o077)
p=Path('/var/run/daemon-arrakis-replication-guard.json');tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(receipt,indent=2)+'\n');tmp.chmod(0o644);os.replace(tmp,p)
