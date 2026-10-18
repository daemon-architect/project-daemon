"""Start an additive native encrypted backup; never cut over or remove source data."""
import json,sys,time
from pathlib import Path
sys.path.insert(0,'/home/operator/daemon-ops');import tls_logging as t
sys.path.insert(0,'/home/operator/daemon-ops/caladan-migration');import access
root=Path(__file__).parent
assert json.loads((root/'native-rehearsal.json').read_text())['state']=='verified'
assert json.loads((root/'controller-restore-verification.json').read_text())['state']=='verified'
assert not (root/'production-backup.json').exists(),'Existing backup must be inspected, never duplicated'
cid=json.loads((root/'replication-connection.json').read_text())['credential_id']
state={'started_at':time.time(),'state':'preparing','cutover':False,'originals_preserved':True,'speed_limit_bytes_per_second':30*1024**2}
def save():(root/'production-backup.json').write_text(json.dumps(state,indent=2)+'\n')
# Create an unshared container so native receiver can create its mountpoints.
code='''import json
from truenas_api_client import Client
with Client(log_py_exceptions=False) as c:
 p=c.call('pool.query',[['name','=','caladan']])[0];assert p['healthy'] and p['status']=='ONLINE'
 d='caladan/enterprise/arrakis-recovery';s=c.call('pool.dataset.query',[['id','=',d]])[0]
 assert s['encrypted'] and not s['locked'] and int(s['available']['parsed'])>17*1024**4
 target=d+'/production';assert not c.call('pool.dataset.query',[['id','=',target]])
 try:
  c.call('pool.dataset.update',d,{'readonly':'OFF'})
  c.call('pool.dataset.create',{'name':target,'inherit_encryption':True,'readonly':'OFF','exec':'OFF','atime':'OFF','compression':'LZ4','sync':'STANDARD'})
 finally:c.call('pool.dataset.update',d,{'readonly':'ON'})
 print(json.dumps({'target_dataset':target,'container_unshared':True,'received_children_readonly':True}))
'''
state.update(access.run(code));save()
snap='migration-encryption-'+time.strftime('%Y%m%dT%H%M%SZ',time.gmtime())
v=t.host('arrakis',r'''import json,sys,subprocess,time
from truenas_api_client import Client
v=json.load(sys.stdin);tag='daemon-encryption-migration';snap=v['snapshot']
roots=['Datastore00/'+x for x in ['HOME','DATA','ISO','VM','daemon-logs','MEDIA','TIME_MACHINE_X','BACKUP']]
def run(*a):return subprocess.check_output(a,stderr=subprocess.PIPE,text=True).strip()
with Client(log_py_exceptions=False) as c:
 p=c.call('pool.query',[['name','=','Datastore00']])[0];assert p['healthy'] and p['status']=='ONLINE'
 # One atomic recursive snapshot command across all explicitly selected roots.
 run('zfs','snapshot','-r',*[d+'@'+snap for d in roots])
 selected=[]
 for d in roots:selected+=run('zfs','list','-H','-t','snapshot','-o','name','-r',d).splitlines()
 assert selected and all(any(s.startswith(d+'@') or s.startswith(d+'/') for d in roots) for s in selected)
 for i in range(0,len(selected),100):run('zfs','hold',tag,*selected[i:i+100])
 estimates={}
 for d in roots:
  p=subprocess.run(['zfs','send','-nP','-c','-R',d+'@'+snap],capture_output=True,text=True,check=True)
  lines=(p.stdout+'\n'+p.stderr).splitlines();sizes=[int(x.split()[-1]) for x in lines if x.startswith('size\t')]
  assert len(sizes)==1;estimates[d]=sizes[0]
 assert sum(estimates.values())<15*1024**4
 print(json.dumps({'source_datasets':roots,'snapshot':snap,'hold_tag':tag,'held_snapshot_count':len(selected),'estimated_stream_bytes':sum(estimates.values()),'estimates':estimates,'excluded':['Datastore00/.system','Datastore00/iocage'],'consistency':'ZFS point-in-time; applications not quiesced'}))
''',{'snapshot':snap},timeout=120)
state.update(v);save()
config={'name':'Arrakis encrypted recovery copy','direction':'PULL','transport':'SSH','ssh_credentials':cid,'sudo':False,'source_datasets':state['source_datasets'],'target_dataset':state['target_dataset'],'recursive':True,'properties':True,'properties_exclude':['mountpoint'],'encryption':True,'encryption_inherit':True,'name_regex':'.*','auto':False,'retention_policy':'NONE','readonly':'SET','allow_from_scratch':False,'speed_limit':state['speed_limit_bytes_per_second'],'retries':3,'logging_level':'INFO','enabled':True}
r=access.run('''import json
from truenas_api_client import Client
with Client(log_py_exceptions=False) as c:
 r=c.call('replication.create',CONFIG)
 j=c.call('replication.run',r['id'])
 print(json.dumps({'task_id':r['id'],'job_id':j,'state':'running','automatic_schedule':False,'destination_retention':'NONE','allow_from_scratch':False}))
'''.replace('CONFIG',repr(config)),timeout=60)
state.update(r);save();print(json.dumps(state))
