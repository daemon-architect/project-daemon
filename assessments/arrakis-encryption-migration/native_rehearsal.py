"""Test native SSH pull with disposable data and encrypted read-only receive."""
import json,sys,time
from pathlib import Path
sys.path.insert(0,'/home/operator/daemon-ops');import tls_logging as t
sys.path.insert(0,'/home/operator/daemon-ops/caladan-migration');import access
root=Path(__file__).parent
cid=json.loads((root/'replication-connection.json').read_text())['credential_id']
stamp=str(int(time.time()));source='Datastore00/daemon-native-rehearsal-'+stamp
dest='caladan/enterprise/arrakis-recovery/native-rehearsal-'+stamp
state={'started_at':time.time(),'source':source,'target':dest,'synthetic_only':True,'state':'preparing'}
def save():(root/'native-rehearsal.json').write_text(json.dumps(state,indent=2)+'\n')
save()
v=t.host('arrakis',r'''import json,sys,subprocess,pathlib,os,hashlib
v=json.load(sys.stdin);d=v['source'];assert d.startswith('Datastore00/daemon-native-rehearsal-')
subprocess.run(['zfs','create','-o','quota=64M','-o','exec=off',d],check=True,capture_output=True)
p=pathlib.Path('/mnt/'+d+'/synthetic.bin');p.write_bytes(os.urandom(1024*1024));p.chmod(0o640)
subprocess.run(['zfs','snapshot',d+'@migration-rehearsal'],check=True,capture_output=True)
subprocess.run(['zfs','allow','-u','arrakis-replication','send',d],check=True,capture_output=True)
print(json.dumps({'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}))''',{'source':source})
state.update(v);save()
config={'name':'Arrakis native encrypted rehearsal '+stamp,'direction':'PULL','transport':'SSH','ssh_credentials':cid,'sudo':False,'source_datasets':[source],'target_dataset':dest,'recursive':True,'properties':True,'properties_exclude':['mountpoint'],'encryption':True,'encryption_inherit':True,'name_regex':'^migration-rehearsal$','auto':False,'retention_policy':'NONE','readonly':'SET','allow_from_scratch':False,'speed_limit':30*1024**2,'retries':1,'logging_level':'INFO','enabled':True}
code='''import json
from truenas_api_client import Client
with Client(log_py_exceptions=False) as c:
 try:
  r=c.call('replication.create',CONFIG)
  j=c.call('replication.run',r['id'])
  print(json.dumps({'task_id':r['id'],'job_id':j,'state':'running'}))
 except Exception as e:print(json.dumps({'state':'failed','type':type(e).__name__,'reason':str(e)[:600]}))
'''.replace('CONFIG',repr(config))
state.update(access.run(code,timeout=60));save();print(json.dumps(state))
