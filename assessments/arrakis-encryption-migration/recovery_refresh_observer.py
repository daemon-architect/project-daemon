"""Expose only bounded non-secret recovery-refresh state to existing monitoring."""
import pathlib,json,time,sys,os
p=pathlib.Path(sys.argv[1])/'current.json';out={'available':False,'checked_at':time.time()}
try:
 d=json.loads(p.read_text());keys=['state','started_at','observed_at','finished_at','completed','total','task_id','job_id','native_job_state','native_percent','datasets_verified','production_paths_changed','automatic_cutover','error_type']
 out.update({k:d[k] for k in keys if k in d});out['available']=True
 if d['state'] in ['PREFLIGHT','REPLICATING'] and time.time()-d['observed_at']>180:out['state']='STOP_STALE_HEARTBEAT'
 c=pathlib.Path(sys.argv[1])/'content-acceptance.json'
 if c.exists():
  a=json.loads(c.read_text());out['content_state']=a.get('state');out['content_observed_at']=a.get('observed_at');out['content_datasets_verified']=a.get('datasets_verified');out['content_samples_verified']=a.get('samples_verified')
  if a.get('state')=='STOP':out['state']='STOP_CONTENT_CHECK'
  elif a.get('state') in ['WAITING','VERIFYING'] and time.time()-a.get('observed_at',0)>600:out['state']='STOP_CONTENT_HEARTBEAT'
except Exception as e:out['error_type']=type(e).__name__
p=pathlib.Path('/var/run/daemon-arrakis-recovery-refresh.json');q=p.with_suffix('.tmp');q.write_text(json.dumps(out,indent=2));q.chmod(0o644);os.replace(q,p)
