import json,sys,hashlib,importlib.util
from pathlib import Path
sys.path.insert(0,'/home/operator/daemon-ops');import tls_logging as t
B=Path(__file__).parent;stage=json.loads((B/'final-recovery-control.json').read_text())['stage']
code='''import pathlib,json,time
from truenas_api_client import Client
b=pathlib.Path('/home/truenas_admin/.daemon-recovery-refresh');a=json.loads((b/'current.json').read_text());c=json.loads((b/'content-acceptance.json').read_text());e=json.loads((b/'expected.json').read_text())
assert a['state']=='PASS_SNAPSHOT_IDENTITY' and c['state']=='PASS_BOUNDED_CONTENT'
assert a['snapshot']==c['snapshot']==e['snapshot'] and c['datasets_verified']==13 and c['samples_verified']==25
with Client(log_py_exceptions=False) as client:
 tasks=client.call('replication.query',[['name','^','Arrakis encrypted recovery copy']]);assert len(tasks)==8 and all(x['state'].get('state')=='FINISHED' and x['name_regex']=='.*' for x in tasks)
 pool=client.call('pool.query',[['name','=','caladan']])[0];assert pool['healthy'] and pool['status']=='ONLINE'
r={'state':'PASS_BOUNDED_CONTENT','snapshot':a['snapshot'],'datasets':c['datasets_verified'],'samples':c['samples_verified'],'tasks':8,'all_filters_restored':True,'observed_at':time.time()}
p=pathlib.Path(OUTPUT);p.write_text(json.dumps(r));p.chmod(0o644)
'''.replace('OUTPUT',repr(stage+'/final-gate.json'))
s=importlib.util.spec_from_file_location('a','/home/operator/daemon-ops/caladan-migration/access.py');a=importlib.util.module_from_spec(s);s.loader.exec_module(a)
worker=stage+'/gate.py';body="import pathlib,hashlib;p=pathlib.Path("+repr(worker)+");s=p.read_bytes();assert hashlib.sha256(s).hexdigest()=="+repr(hashlib.sha256(code.encode()).hexdigest())+";exec(compile(s,str(p),'exec'))"
remote=a.PRE+'\n'+'\n'.join(['import pathlib,shlex,time','p=pathlib.Path('+repr(worker)+');p.write_text('+repr(code)+');p.chmod(0o600)','body='+repr(body),'task=call("cronjob.create",{"user":"root","command":"python3 -c "+shlex.quote(body),"description":"Verify final recovery cutover gate","enabled":False,"stdout":False,"stderr":False})','job=call("cronjob.run",task["id"])','for i in range(20):',' j=call("core.get_jobs",[["id","=",job]])[0]',' if j["state"]=="SUCCESS":break',' assert j["state"] in ["RUNNING","WAITING"]',' time.sleep(1)','else:raise RuntimeError("Final gate receipt timeout")','print(pathlib.Path('+repr(stage+'/final-gate.json')+').read_text())'])
compile(remote,'gate-transport','exec');r=a.run(remote,timeout=45)
(B/'final-recovery-acceptance.json').write_text(json.dumps(r,indent=2))
out=t.host('arrakis', '''import pathlib,json,sys
v=json.load(sys.stdin);b=pathlib.Path('/var/lib/daemon/arrakis-local-encryption');plan=json.loads((b/'final-sync-plan.json').read_text());assert v['snapshot']==plan['snapshot'] and v['state']=='PASS_BOUNDED_CONTENT';p=b/'cutover/final-recovery-acceptance.json';p.write_text(json.dumps(v,indent=2));p.chmod(0o600);print(json.dumps({'matching_final_recovery_gate':True,'datasets':v['datasets'],'samples':v['samples']}))
''',r,timeout=30);print(json.dumps(out))
