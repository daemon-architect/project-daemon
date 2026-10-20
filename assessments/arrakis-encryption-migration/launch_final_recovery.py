"""Internal-only final recovery launch. Never print or publish the private sample manifest."""
import json,sys,hashlib,importlib.util,time
from pathlib import Path
sys.path.insert(0,'/home/operator/daemon-ops');import tls_logging as t
B=Path(__file__).parent
sample=(B/'recovery_sample_manifest.py').read_text().replace("B/'catchup-plan.json'","B/'final-sync-plan.json'")
code='''import pathlib,json,subprocess,sys
b=pathlib.Path('/var/lib/daemon/arrakis-local-encryption');v=json.load(sys.stdin);plan=json.loads((b/'final-sync-plan.json').read_text());accepted=json.loads((b/'acceptance-watcher.json').read_text())
assert accepted['state']=='PASS_BOUNDED_ACCEPTANCE' and accepted['snapshot']==plan['snapshot']
def run(a):
 p=subprocess.run(a,capture_output=True,text=True,timeout=90);assert p.returncode==0,'Native final recovery input check failed';return p.stdout.strip()
rows=[]
for row in plan['datasets']:
 src=row['source'];old=src+'@'+plan['prior_snapshot'];new=src+'@'+plan['snapshot']
 assert run(['zfs','get','-Hp','-o','value','readonly',src])=='on'
 assert int(run(['zfs','get','-Hp','-o','value','written@'+plan['snapshot'],src]))==0
 r=subprocess.run(['zfs','send','-nP','-p','-L','-c','-i',old,new],capture_output=True,text=True,timeout=90);assert r.returncode==0
 sizes=[int(s.split()[-1]) for s in (r.stdout+'\\n'+r.stderr).splitlines() if s.startswith('size')];assert len(sizes)==1
 rows.append({'relative':src.split('/',1)[1],'baseline_guid':run(['zfs','get','-Hp','-o','value','guid',old]),'latest_guid':run(['zfs','get','-Hp','-o','value','guid',new]),'estimated_bytes':sizes[0]})
manifest=json.loads(run(['python3','-c',v['sample_source']]))
print(json.dumps({'expected':{'baseline':plan['prior_snapshot'],'snapshot':plan['snapshot'],'datasets':rows,'estimated_bytes':sum(x['estimated_bytes'] for x in rows)},'manifest':manifest}))
'''
private=t.host('arrakis',code,{'sample_source':sample},timeout=240)
s=importlib.util.spec_from_file_location('access','/home/operator/daemon-ops/caladan-migration/access.py');a=importlib.util.module_from_spec(s);s.loader.exec_module(a)
stamp=str(int(time.time()));stage='/home/truenas_admin/.daemon-final-recovery-'+stamp
worker_hash=hashlib.sha256((B/'recovery_refresh_worker.py').read_bytes()).hexdigest();content_hash=hashlib.sha256((B/'recovery_content_verifier.py').read_bytes()).hexdigest()
root_code='''import pathlib,json,shutil,time,hashlib,shlex
from truenas_api_client import Client
S=pathlib.Path(STAGE);B=pathlib.Path('/home/truenas_admin/.daemon-recovery-refresh');v=json.loads((S/'private-input.json').read_text());old=json.loads((B/'current.json').read_text());old_content=json.loads((B/'content-acceptance.json').read_text())
assert old['state']=='PASS_SNAPSHOT_IDENTITY' and old_content['state']=='PASS_BOUNDED_CONTENT'
assert hashlib.sha256((B/'worker.py').read_bytes()).hexdigest()==WORKER_HASH
assert hashlib.sha256((B/'content-verifier.py').read_bytes()).hexdigest()==CONTENT_HASH
archive=S/'previous';archive.mkdir(mode=0o700)
for name in ['expected.json','sample-manifest.json','current.json','content-acceptance.json','prior-task-filters.json']:
 shutil.copy2(B/name,archive/name);(archive/name).chmod(0o600)
for name,value in [('expected.json',v['expected']),('sample-manifest.json',v['manifest']),('current.json',{'state':'PREFLIGHT','started_at':time.time(),'observed_at':time.time(),'completed':0,'total':8}),('content-acceptance.json',{'state':'WAITING','observed_at':time.time()})]:
 p=B/name;p.write_text(json.dumps(value));p.chmod(0o600)
def launch(c,name,digest,description):
 p=B/name;body='import pathlib,hashlib,sys;p=pathlib.Path('+repr(str(p))+');s=p.read_bytes();assert hashlib.sha256(s).hexdigest()=='+repr(digest)+';sys.argv=[str(p),'+repr(str(B))+'];exec(compile(s,str(p),"exec"))'
 task=c.call('cronjob.create',{'user':'root','command':'python3 -c '+shlex.quote(body),'description':description,'enabled':False,'stdout':False,'stderr':False})
 return {'cron_id':task['id'],'job_id':c.call('cronjob.run',task['id'])}
with Client(log_py_exceptions=False) as c:
 tasks={'copy':launch(c,'worker.py',WORKER_HASH,'Final encrypted recovery delta; no cutover'),'content':launch(c,'content-verifier.py',CONTENT_HASH,'Final independent bounded content acceptance')}
(S/'control.json').write_text(json.dumps({'state':'FINAL_RECOVERY_LAUNCHED','tasks':tasks,'observed_at':time.time(),'estimated_bytes':v['expected']['estimated_bytes']}));(S/'control.json').chmod(0o644)
'''.replace('STAGE',repr(stage)).replace('WORKER_HASH',repr(worker_hash)).replace('CONTENT_HASH',repr(content_hash))
setup_path=stage+'/root-setup.py'
setup_hash=hashlib.sha256(root_code.encode()).hexdigest()
launch_body="import pathlib,hashlib;p=pathlib.Path("+repr(setup_path)+");s=p.read_bytes();assert hashlib.sha256(s).hexdigest()=="+repr(setup_hash)+";exec(compile(s,str(p),'exec'))"
remote=a.PRE+'\n'+'\n'.join([
 'import pathlib,shlex,hashlib,time',
 'S=pathlib.Path('+repr(stage)+');S.mkdir(mode=0o700)',
 'v='+repr(private),
 'p=S/"private-input.json";p.write_text(json.dumps(v));p.chmod(0o600)',
 'setup='+repr(root_code),
 'p=S/"root-setup.py";p.write_text(setup);p.chmod(0o600)',
 'body='+repr(launch_body),
 'task=call("cronjob.create",{"user":"root","command":"python3 -c "+shlex.quote(body),"description":"Stage final independent recovery delta","enabled":False,"stdout":False,"stderr":False})',
 'job=call("cronjob.run",task["id"])',
 'print(json.dumps({"state":"FINAL_RECOVERY_SETUP_LAUNCHED","cron_id":task["id"],"job_id":job,"stage":str(S)}))',
])
compile(root_code,'final-recovery-setup','exec');compile(remote,'final-recovery-transport','exec')
r=a.run(remote,timeout=60);(B/'final-recovery-control.json').write_text(json.dumps(r,indent=2));print(json.dumps(r))
