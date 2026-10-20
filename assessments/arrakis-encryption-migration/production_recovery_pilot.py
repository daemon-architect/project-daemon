"""Bounded incremental ISO pilot; preserve originals, destination history and encryption."""
import sys,json,time,pathlib,importlib.util
sys.path.insert(0,'/home/operator/daemon-ops');import tls_logging as t
B=pathlib.Path(__file__).parent
snapshot='production-recovery-pilot-'+time.strftime('%Y%m%dT%H%M%SZ',time.gmtime())
code=r'''import json,sys,subprocess
from truenas_api_client import Client
v=json.load(sys.stdin);ds='Datastore00/encrypted/ISO';base='encrypted-final-20261020T204833Z'
def run(a):return subprocess.check_output(a,text=True,stderr=subprocess.PIPE).strip()
assert run(['zfs','get','-Hp','-o','value','keystatus',ds])=='available'
with Client(log_py_exceptions=False) as c:
 u=c.call('user.query',[['username','=','arrakis-replication']])[0];assert not u['roles'] and not u['sudo_commands_nopasswd']
 c.call('pool.snapshot.create',{'dataset':ds,'name':v['snapshot'],'recursive':False})
run(['zfs','allow','-u','arrakis-replication','send,hold,release',ds])
p=subprocess.run(['runuser','-u','arrakis-replication','--','/usr/sbin/zfs','send','-nP','-i',ds+'@'+base,ds+'@'+v['snapshot']],capture_output=True,text=True)
assert p.returncode==0,'Delegated dry send failed'
sizes=[int(x.split()[-1]) for x in (p.stdout+'\n'+p.stderr).splitlines() if x.startswith('size')];assert len(sizes)==1 and sizes[0]<64*1024**2
print(json.dumps({'snapshot':v['snapshot'],'estimated_bytes':sizes[0],'guid':run(['zfs','get','-Hp','-o','value','guid',ds+'@'+v['snapshot']]),'delegated_send_verified':True}))
'''
v=t.host('arrakis',code,{'snapshot':snapshot},timeout=45)
s=importlib.util.spec_from_file_location('a','/home/operator/daemon-ops/caladan-migration/access.py');a=importlib.util.module_from_spec(s);s.loader.exec_module(a)
remote=a.PRE+'''
import pathlib,subprocess,time
v=INPUT;b=pathlib.Path('/home/truenas_admin/.daemon-production-recovery-pilot');assert not b.exists();b.mkdir(mode=0o700)
x=call('replication.query',[['id','=',6]])[0]
assert x['source_datasets']==['Datastore00/ISO'] and x['encryption'] and not x['auto'] and not x['allow_from_scratch'] and x['retention_policy']=='NONE'
d=call('pool.dataset.query',[['id','=','caladan/enterprise/arrakis-recovery']])[0];assert d['encrypted'] and not d['locked'] and int(d['available']['parsed'])>2*1024**4
fields=['source_datasets','properties','properties_exclude','name_regex'];old={k:x[k] for k in fields};(b/'before.json').write_text(json.dumps(old));(b/'before.json').chmod(0o600)
new={'source_datasets':['Datastore00/encrypted/ISO'],'properties':False,'properties_exclude':[],'name_regex':'^(encrypted-final-20261020T204833Z|'+v['snapshot']+')$'}
try:call('replication.update',6,new)
except Exception:
 call('replication.update',6,old);raise
job=call('replication.run',6);(b/'control.json').write_text(json.dumps({'job_id':job,'snapshot':v['snapshot'],'expected_guid':v['guid']}));(b/'control.json').chmod(0o600)
print(json.dumps({'job_id':job,'snapshot':v['snapshot'],'estimated_bytes':v['estimated_bytes'],'scheduled':False,'allow_from_scratch':False,'history_deletion':False}))
'''.replace('INPUT',repr(v))
r=a.run(remote,timeout=60);(B/'production-recovery-pilot-control.json').write_text(json.dumps(r,indent=2));print(json.dumps(r))
