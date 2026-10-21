"""Continue verified incremental recovery; retain all existing destination history."""
import sys,json,time,pathlib,importlib.util
sys.path.insert(0,'/home/operator/daemon-ops');import tls_logging as t
B=pathlib.Path(__file__).parent
snap='production-recovery-'+time.strftime('%Y%m%dT%H%M%SZ',time.gmtime())
source=r'''import json,sys,subprocess
from truenas_api_client import Client
v=json.load(sys.stdin);roots=['BACKUP','MEDIA','TIME_MACHINE_X','VM','ISO','daemon-logs','HOME','DATA'];parent='Datastore00/encrypted';base='encrypted-final-20261020T204833Z'
def z(*a):return subprocess.check_output(['/usr/sbin/zfs',*a],text=True,stderr=subprocess.PIPE).strip()
assert z('get','-Hp','-o','value','keystatus',parent)=='available'
with Client(log_py_exceptions=False) as c:
 assert c.call('pool.query',[['name','=','Datastore00']])[0]['status']=='ONLINE'
 c.call('pool.snapshot.create',{'dataset':parent,'name':v['snapshot'],'recursive':True})
rows=[];total=0
for root in roots:
 ds=parent+'/'+root
 z('allow','-u','arrakis-replication','send,hold,release',ds)
 for child in z('list','-Hr','-o','name',ds).splitlines():
  p=subprocess.run(['runuser','-u','arrakis-replication','--','/usr/sbin/zfs','send','-nP','-i',child+'@'+base,child+'@'+v['snapshot']],capture_output=True,text=True)
  assert p.returncode==0,'Delegated incremental estimate failed'
  sizes=[int(x.split()[-1]) for x in (p.stdout+'\n'+p.stderr).splitlines() if x.startswith('size')];assert len(sizes)==1
  total+=sizes[0];rows.append({'relative':child[len(parent)+1:],'guid':z('get','-Hp','-o','value','guid',child+'@'+v['snapshot'])})
assert len(rows)==13 and total<2*1024**3,'Unexpected dataset count or incremental size'
print(json.dumps({'snapshot':v['snapshot'],'rows':rows,'estimated_bytes':total}))
'''
v=t.host('arrakis',source,{'snapshot':snap},timeout=90)
s=importlib.util.spec_from_file_location('a','/home/operator/daemon-ops/caladan-migration/access.py');a=importlib.util.module_from_spec(s);s.loader.exec_module(a)
remote=a.PRE+'''
import pathlib,subprocess
v=INPUT;b=pathlib.Path('/home/truenas_admin/.daemon-production-recovery-transition');assert not b.exists();b.mkdir(mode=0o700)
roots=['BACKUP','MEDIA','TIME_MACHINE_X','VM','ISO','daemon-logs','HOME','DATA'];target='caladan/enterprise/arrakis-recovery/production/'
def z(p,d):return subprocess.check_output(['/usr/sbin/zfs','get','-Hp','-o','value',p,d],text=True,stderr=subprocess.PIPE).strip()
d=call('pool.dataset.query',[['id','=','caladan/enterprise/arrakis-recovery']])[0]
assert d['encrypted'] and not d['locked'] and int(d['available']['parsed'])>2*1024**4+v['estimated_bytes']
assert call('pool.query',[['name','=','caladan']])[0]['status']=='ONLINE'
old={};fields=['source_datasets','properties','properties_exclude','name_regex','auto','schedule']
for i,root in enumerate(roots,2):
 x=call('replication.query',[['id','=',i]])[0]
 assert x['target_dataset']==target+root and x['encryption'] and not x['auto'] and not x['allow_from_scratch'] and x['retention_policy']=='NONE' and x['state']['state']=='FINISHED'
 assert z('written',target+root)=='0','Destination changed since snapshot'
 old[str(i)]={k:x[k] for k in fields}
(b/'before.json').write_text(json.dumps(old));(b/'before.json').chmod(0o600)
(b/'expected.json').write_text(json.dumps(v));(b/'expected.json').chmod(0o600)
regex='^(encrypted-final-20261020T204833Z|production-recovery(-pilot)?-[0-9]{8}T[0-9]{6}Z|auto-[0-9]{4}-[0-9]{2}-[0-9]{2}_[0-9]{2}-[0-9]{2})$'
changed=[]
try:
 for i,root in enumerate(roots,2):
  call('replication.update',i,{'source_datasets':['Datastore00/encrypted/'+root],'properties':False,'properties_exclude':[],'name_regex':regex});changed.append(i)
except Exception:
 for i in reversed(changed):call('replication.update',i,old[str(i)])
 raise
# Native scheduler interrupt replaces its pending list: never submit a burst.
jobs={str(i):None for i in range(2,10)}
jobs['2']=call('replication.run',2)
(b/'jobs.json').write_text(json.dumps(jobs));(b/'jobs.json').chmod(0o600)
print(json.dumps({'jobs':jobs,'dataset_count':len(v['rows']),'estimated_bytes':v['estimated_bytes'],'snapshot':v['snapshot'],'scheduled':False,'retained_history':True}))
'''.replace('INPUT',repr(v))
r=a.run(remote,timeout=90);(B/'production-recovery-transition-control.json').write_text(json.dumps(r,indent=2));print(json.dumps(r))
