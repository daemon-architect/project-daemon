"""Arrakis native policy transition. Requires fresh recovery gate JSON on stdin."""
import json,sys,pathlib,time,os,subprocess
from truenas_api_client import Client
v=json.load(sys.stdin);assert v['state']=='RECOVERY_METADATA_VERIFIED' and v['scheduled']=='PASS' and 0<=time.time()-v['observed_at']<600
os.umask(0o077);dataset='Datastore00/encrypted/BACKUP'
assert subprocess.check_output(['zpool','list','-H','-o','health','Datastore00'],text=True).strip()=='ONLINE'
with Client(log_py_exceptions=False) as c:
 rows=c.call('pool.snapshottask.query');parents=[x for x in rows if x['dataset']=='Datastore00' and x['enabled'] and x['recursive']];assert len(parents)==1
 p=parents[0];assert p['lifetime_value']==30 and p['lifetime_unit']=='DAY'
 assert not any(x['dataset']==dataset for x in rows),'Child policy already exists; review rather than overwrite'
 assert not any(x['state']=='RUNNING' and any(w in x['method'] for w in ['replication','snapshot']) for x in c.call('core.get_jobs'))
 assert dataset not in p['exclude']
 snapshots=subprocess.check_output(['zfs','list','-Hr','-t','snapshot','-o','name',dataset],text=True).splitlines();assert len(snapshots)>=5
 cp=pathlib.Path('/var/lib/daemon/retention')/str(time.time_ns());cp.mkdir(parents=True,mode=0o700);(cp/'source-policy.json').write_text(json.dumps(p,default=str))
 new=None
 try:
  c.call('pool.snapshottask.update',p['id'],{'exclude':p['exclude']+[dataset]})
  data={k:p[k] for k in ['naming_schema','schedule','allow_empty']};data.update(dataset=dataset,recursive=True,exclude=[],lifetime_value=7,lifetime_unit='DAY',enabled=True)
  new=c.call('pool.snapshottask.create',data)
  after=c.call('pool.snapshottask.query');parent=next(x for x in after if x['id']==p['id']);child=next(x for x in after if x['id']==new['id'])
  assert dataset in parent['exclude'] and parent['lifetime_value']==30 and child['enabled'] and child['lifetime_value']==7
 except Exception as error:
  if new:c.call('pool.snapshottask.delete',new['id'])
  c.call('pool.snapshottask.update',p['id'],{'exclude':p['exclude']})
  print(json.dumps({'changed':False,'rolled_back':True,'error_type':type(error).__name__,'validation':str(error).replace(dataset,'BACKUP_DATASET').replace('Datastore00','POOL')[:1200]}));sys.exit(0)
 assert subprocess.check_output(['zfs','list','-Hr','-t','snapshot','-o','name',dataset],text=True).splitlines()==snapshots
 print(json.dumps({'observed_at':time.time(),'parent_id':p['id'],'backup_task_id':new['id'],'general_retention_days':30,'backup_retention_days':7,'schedule_preserved':child['schedule']==p['schedule'],'naming_preserved':child['naming_schema']==p['naming_schema'],'existing_snapshot_count':len(snapshots),'snapshots_deleted':0,'checkpoint':str(cp),'next_scheduled_cycle_verified':False}))
