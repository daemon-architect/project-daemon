"""Resume prepared backup safely after controller sizing timeout; never create new source snapshots."""
import json,sys,time
from pathlib import Path
sys.path.insert(0,'/home/operator/daemon-ops');import tls_logging as t
sys.path.insert(0,'/home/operator/daemon-ops/caladan-migration');import access
root=Path(__file__).parent;p=root/'production-backup.json';state=json.loads(p.read_text());assert state['state']=='preparing' and 'task_id' not in state
roots=['Datastore00/'+x for x in ['HOME','DATA','ISO','VM','daemon-logs','MEDIA','TIME_MACHINE_X','BACKUP']]
v=t.host('arrakis',r'''import json,sys,subprocess
from truenas_api_client import Client
v=json.load(sys.stdin);roots=v['roots'];tag='daemon-encryption-migration'
with Client(log_py_exceptions=False) as c:
 p=c.call('pool.query',[['name','=','Datastore00']])[0];assert p['healthy'] and p['status']=='ONLINE'
 d=c.call('pool.dataset.query',[['id','=','Datastore00']])[0]
 names=subprocess.check_output(['zfs','list','-H','-t','snapshot','-o','name','-r',roots[0]],text=True).splitlines()
 ss=[x.split('@')[1] for x in names if x.startswith(roots[0]+'@migration-encryption-')];assert len(ss)==1;snap=ss[0]
 allsnap=[]
 for r in roots:
  names=subprocess.check_output(['zfs','list','-H','-t','snapshot','-o','name','-r',r],text=True).splitlines();assert r+'@'+snap in names;allsnap+=names
 held=[]
 for i in range(0,len(allsnap),100):
  rows=subprocess.check_output(['zfs','holds','-H',*allsnap[i:i+100]],text=True).splitlines()
  held += [x.split('\t')[0] for x in rows if x.split('\t')[1]==tag]
 assert set(allsnap)<=set(held)
 print(json.dumps({'source_datasets':roots,'snapshot':snap,'hold_tag':tag,'held_snapshot_count':len(set(held)),'source_pool_used_bytes':int(d['used']['parsed']),'source_pool_available_bytes':int(d['available']['parsed']),'source_healthy':True,'consistency':'ZFS point-in-time; applications not quiesced'}))
''',{'roots':roots},timeout=60)
state.update(v);state['sizing_note']='Fresh send dry run exceeded controller timeout. Capacity gate uses current allocated source pool bytes plus 20% margin and prior complete stream estimate.'
state['prior_estimated_stream_bytes']=json.loads((root/'transfer-estimates.json').read_text())['total_stream_bytes']
cid=json.loads((root/'replication-connection.json').read_text())['credential_id']
config={'name':'Arrakis encrypted recovery copy','direction':'PULL','transport':'SSH','ssh_credentials':cid,'sudo':False,'source_datasets':roots,'target_dataset':state['target_dataset'],'recursive':True,'properties':True,'properties_exclude':['mountpoint'],'encryption':True,'encryption_inherit':True,'name_regex':'.*','auto':False,'retention_policy':'NONE','readonly':'SET','allow_from_scratch':False,'speed_limit':state['speed_limit_bytes_per_second'],'retries':3,'logging_level':'INFO','enabled':True}
p.write_text(json.dumps(state,indent=2)+'\n')
code='''import json
from truenas_api_client import Client
with Client(log_py_exceptions=False) as c:
 p=c.call('pool.query',[['name','=','caladan']])[0];assert p['healthy'] and p['status']=='ONLINE'
 ds=c.call('pool.dataset.query',[['id','=','caladan/enterprise/arrakis-recovery']])[0]
 available=int(ds['available']['parsed']);assert available>USED*1.2 and ds['encrypted'] and not ds['locked']
 assert not c.call('replication.query',[['name','=','Arrakis encrypted recovery copy']])
 r=c.call('replication.create',CONFIG)
 j=c.call('replication.run',r['id'])
 print(json.dumps({'task_id':r['id'],'job_id':j,'state':'running','destination_available_before_bytes':available,'capacity_margin_factor':1.2,'automatic_schedule':False,'destination_retention':'NONE','allow_from_scratch':False}))
'''.replace('USED',str(state['source_pool_used_bytes'])).replace('CONFIG',repr(config))
state.update(access.run(code,timeout=60));p.write_text(json.dumps(state,indent=2)+'\n');print(json.dumps(state))
