"""One-shot bounded watcher: verify the completed catch-up, never cut over."""
import pathlib,json,time,subprocess,hashlib,fcntl,os
B=pathlib.Path('/var/lib/daemon/arrakis-local-encryption');os.umask(0o077)
l=(B/'acceptance-watcher.lock').open('w');fcntl.flock(l,fcntl.LOCK_EX|fcntl.LOCK_NB)
cfg=json.loads((B/'acceptance-watcher-config.json').read_text());out={'state':'WAITING_FOR_CATCHUP','started_at':time.time(),'production_paths_changed':False}
def save():
 out['observed_at']=time.time();p=B/'acceptance-watcher.tmp';p.write_text(json.dumps(out,indent=2));p.replace(B/'acceptance-watcher.json')
try:
 while time.time()-out['started_at']<6*3600:
  d=json.loads((B/'current.json').read_text());assert d['phase']=='encrypted_working_final_sync'
  if d['state']=='STOP':raise RuntimeError('Copy stopped')
  if d['state']=='READY_FOR_LOCAL_CONTENT_VERIFICATION':
   assert d.get('latest_snapshot_plan')=='final-sync-plan.json'
   out['state']='VERIFYING';save()
   for name,digest in cfg['workers'].items():
    p=B/name;assert hashlib.sha256(p.read_bytes()).hexdigest()==digest
    subprocess.run(['python3',str(p)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=600)
   a=json.loads((B/'local-content-verification.json').read_text());e=json.loads((B/'empty-structure-verification.json').read_text());plan=json.loads((B/'final-sync-plan.json').read_text())
   assert a['snapshot']==e['snapshot']==plan['snapshot']
   assert len(a['results'])==len(plan['datasets']) and e['state']=='PASS'
   assert all(r['state'] in ['PASS','NO_NONEMPTY_SAMPLE'] and r['destination_unmounted'] for r in a['results'])
   assert {r['dataset_number'] for r in a['results'] if r['state']=='NO_NONEMPTY_SAMPLE'}=={r['dataset_number'] for r in e['results']}
   out.update(state='PASS_BOUNDED_ACCEPTANCE',datasets=len(a['results']),samples=sum(r['samples'] for r in a['results']),snapshot=plan['snapshot']);break
  assert d['state'] in ['preflight','copying']
  assert time.time()-d['observed_at']<300,'Copy heartbeat stale'
  save();time.sleep(30)
 else:out['state']='STOP_TIMEOUT'
except Exception as e:out.update(state='STOP',error_type=type(e).__name__)
finally:out['finished_at']=time.time();save()
