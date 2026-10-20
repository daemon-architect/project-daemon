import sys,json
from pathlib import Path
sys.path.insert(0,'/home/operator/daemon-ops');import tls_logging as t
B=Path(__file__).parent
proof={k:json.loads((B/('cutover-'+k+'-verify_paused.json')).read_text()) for k in ['forge','log']}
assert all(x['state']=='PAUSED' for x in proof.values())
code='''import pathlib,json,sys,time,subprocess,hashlib,shlex
from truenas_api_client import Client
b=pathlib.Path('/var/lib/daemon/arrakis-local-encryption');d=b/'cutover';v=json.load(sys.stdin)
assert time.time()-min(x['observed_at'] for x in v.values())<300
(d/'client-quiescence.json').write_text(json.dumps({'forge_paused':True,'log_paused':True,'observed_at':time.time()}))
p=subprocess.run(['python3',str(b/'cutover_nas.py'),'freeze'],capture_output=True,text=True,timeout=180)
r=json.loads(p.stdout);assert r['state']=='FROZEN'
for name in ['current.json','acceptance-watcher.json','local-content-verification.json','empty-structure-verification.json']:
 dest=d/('before-final-'+name);assert not dest.exists();dest.write_bytes((b/name).read_bytes());dest.chmod(0o600)
worker=b/'final_sync_worker.py';digest=hashlib.sha256(worker.read_bytes()).hexdigest()
body='import pathlib,hashlib;p=pathlib.Path('+repr(str(worker))+');s=p.read_bytes();assert hashlib.sha256(s).hexdigest()=='+repr(digest)+';exec(compile(s,str(p),"exec"))'
with Client(log_py_exceptions=False) as c:
 task=c.call('cronjob.create',{'user':'root','command':'python3 -c '+shlex.quote(body),'description':'Guarded final encrypted working sync; no automatic cutover','enabled':False,'stdout':False,'stderr':False})
 job=c.call('cronjob.run',task['id'])
print(json.dumps({'state':'FINAL_SYNC_LAUNCHED','cron_id':task['id'],'job_id':job,'observed_at':time.time(),'production_paths_changed':False}))
'''
r=t.host('arrakis',code,proof,timeout=240);(B/'final-sync-control.json').write_text(json.dumps(r,indent=2));print(json.dumps(r))
