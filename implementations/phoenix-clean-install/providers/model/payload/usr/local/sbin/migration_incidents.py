"""Convert current migration evidence to Phoenix incidents; no operational actions."""
def incidents(caladan,now):
 base={'node':'host:caladan','observed_at':now,'impact':[],'evidence':'Native replication state and migration guard','causality':'Backup observation; production storage remains on Arrakis.'}
 def issue(key,title,detail,status='failed'):
  return dict(base,id='migration:'+key,title=title,detail=detail,status=status)
 if not caladan.get('available') or now-caladan.get('observed_at',0)>180:
  return [issue('unavailable','Arrakis backup monitoring unavailable','Caladan observation is missing or stale. Backup health cannot be confirmed.')]
 m=caladan.get('migration',{})
 if not m.get('available') or now-m.get('observed_at',0)>180:
  return [issue('unavailable','Arrakis backup monitoring unavailable','Native migration status could not be read. Inspect the Caladan replication task.')]
 out=[];state=m.get('task_state','UNKNOWN')
 if state in ['ERROR','FAILED','ABORTED','HOLD']:
  out.append(issue('job','Arrakis recovery copy needs attention','Native replication reports '+state+'. Inspect the failed task and available recovery copies before retrying.'))
 elif state not in ['RUNNING','FINISHED','WAITING']:
  out.append(issue('state','Arrakis recovery copy is not running','Native task state: '+state+'. Inspect the configured recovery job and its latest evidence.'))
 if not m.get('pool_healthy'):out.append(issue('pool','Caladan backup storage is unhealthy','Pool health is not ONLINE/healthy. Inspect the native recovery guard before allowing another copy.'))
 if m.get('destination_available_bytes',0)<2*1024**4:out.append(issue('space','Arrakis backup space is below its safety limit','Less than 2 TiB remains within the recovery staging quota.'))
 if not m.get('encrypted') or m.get('locked'):out.append(issue('encryption','Encrypted backup destination unavailable','Destination encryption is unavailable or locked.'))
 g=m.get('guard',{})
 if g.get('state')!='healthy' or now-g.get('checked_at',0)>180:
  out.append(issue('guard','Arrakis backup safety check needs attention','Guard is '+str(g.get('state','unavailable'))+'; latest check must be no older than three minutes.'))
 if state=='RUNNING' and now-m.get('last_progress_at',now)>600:
  out.append(issue('stalled','Arrakis backup progress has stalled','No observed byte or snapshot progress for ten minutes. This may be a metadata phase; inspect the task before intervening.','degraded'))
 v=m.get('verification')
 if v is not None:
  scheduled=v.get('scheduled_recovery') or {}
  if scheduled.get('state')=='FAIL':out.append(issue('scheduled-recovery','Daily Arrakis recovery verification failed','Expected midnight recovery snapshots or completed scheduled jobs are missing. Inspect task history and recovery capacity.'))
  if v.get('state') in ['FAIL','CHECK_FAILED','unavailable'] or now-v.get('observed_at',0)>600:
   out.append(issue('verification','Arrakis recovery verification needs attention','Metadata verification is '+str(v.get('state','unknown'))+'. '+('Check error: '+str(v['error_type'])+'. ' if v.get('error_type') else '')+'Inspect recovery snapshot and dataset evidence; this check does not establish restore readiness.'))
 return out
