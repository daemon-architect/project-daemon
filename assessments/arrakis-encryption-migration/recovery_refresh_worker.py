"""Sequential native recovery refresh with common-baseline and destination gates."""
import pathlib,json,subprocess,time,re,os,sys,fcntl
from truenas_api_client import Client
B=pathlib.Path(sys.argv[1]);os.umask(0o077)
lock=(B/'worker.lock').open('w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
expected=json.loads((B/'expected.json').read_text());ROOT='caladan/enterprise/arrakis-recovery/production'
state={'state':'PREFLIGHT','started_at':time.time(),'completed':0,'total':8,'production_paths_changed':False,'automatic_cutover':False}
def save():
 state['observed_at']=time.time();p=B/'current.tmp';p.write_text(json.dumps(state,indent=2));p.replace(B/'current.json')
def prop(d,k):return subprocess.check_output(['zfs','get','-Hp','-o','value',k,d],text=True,stderr=subprocess.PIPE,timeout=45).strip()
def guard(c):
 pool=c.call('pool.query',[['name','=','caladan']])[0];assert pool['healthy'] and pool['status']=='ONLINE','Pool health gate'
 assert int(prop(ROOT,'available'))>2*1024**4,'Recovery reserve gate'
 assert prop(ROOT,'encryption')!='off' and prop(ROOT,'keystatus')=='available','Encryption gate'
def verify(row):
 d=ROOT+'/'+row['relative'];assert prop(d+'@'+expected['snapshot'],'guid')==row['latest_guid'],'New snapshot GUID mismatch'
 assert prop(d,'readonly')=='on' and prop(d,'keystatus')=='available' and prop(d,'encryption')!='off','Destination safety properties'
 assert prop(d,'receive_resume_token')=='-','Partial receive remains'
try:
 with Client(log_py_exceptions=False) as c:
  guard(c);assert int(prop(ROOT,'available'))>expected['estimated_bytes']+2*1024**4
  tasks=c.call('replication.query',[['name','^','Arrakis encrypted recovery copy']]);assert len(tasks)==8
  assert all(x['state'].get('state')=='FINISHED' and not x['auto'] and x['retention_policy']=='NONE' and not x['allow_from_scratch'] and x['readonly']=='SET' for x in tasks)
  snapshot_regex='^(?:'+re.escape(expected['baseline'])+'|'+re.escape(expected['snapshot'])+')$'
  prior={str(t['id']):{'name_regex':t['name_regex']} for t in tasks};(B/'prior-task-filters.json').write_text(json.dumps(prior,indent=2))
  # Small roots first provide early native incremental verification before the large backup.
  tasks.sort(key=lambda t:sum(x['estimated_bytes'] for x in expected['datasets'] if x['relative']==t['source_datasets'][0].split('/',1)[1] or x['relative'].startswith(t['source_datasets'][0].split('/',1)[1]+'/')))
  for task in tasks:
   guard(c);assert len(task['source_datasets'])==1
   relative=task['source_datasets'][0].split('/',1)[1];assert task['target_dataset']==ROOT+'/'+relative
   rows=[r for r in expected['datasets'] if r['relative']==relative or r['relative'].startswith(relative+'/')];assert rows
   for row in rows:
    d=ROOT+'/'+row['relative'];assert prop(d+'@'+expected['baseline'],'guid')==row['baseline_guid'];assert prop(d,'receive_resume_token')=='-'
   c.call('replication.update',task['id'],{'name_regex':snapshot_regex})
   job=c.call('replication.run',task['id']);state.update(state='REPLICATING',task_id=task['id'],job_id=job);save()
   started=time.time()
   while True:
    guard(c);j=c.call('core.get_jobs',[['id','=',job]])[0]
    state['native_job_state']=j['state'];state['native_percent']=j.get('progress',{}).get('percent');save()
    if j['state']=='SUCCESS':break
    assert j['state'] in ['RUNNING','WAITING'],'Native replication failed'
    assert time.time()-started<10*3600,'Native task exceeded bounded monitoring period'
    time.sleep(15)
   for row in rows:verify(row)
   c.call('replication.update',task['id'],prior[str(task['id'])]);state['completed']+=1;save()
  guard(c)
  for row in expected['datasets']:verify(row)
  state.update(state='PASS_SNAPSHOT_IDENTITY',datasets_verified=len(expected['datasets']),snapshot=expected['snapshot'])
except Exception as e:
 # The existing one-minute Caladan guard handles unsafe pool/key/headroom conditions.
 # Never force rollback, destroy snapshots, retry from scratch or hide native errors.
 state.update(state='STOP',error_type=type(e).__name__)
finally:
 state['finished_at']=time.time();save()
