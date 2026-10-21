"""Verify every incremental snapshot before enabling daily recovery copies."""
import importlib.util,json,pathlib
B=pathlib.Path(__file__).parent
s=importlib.util.spec_from_file_location('a','/home/operator/daemon-ops/caladan-migration/access.py');a=importlib.util.module_from_spec(s);s.loader.exec_module(a)
code=a.PRE+'''
import pathlib,subprocess,datetime
b=pathlib.Path('/home/truenas_admin/.daemon-production-recovery-transition');v=json.loads((b/'expected.json').read_text());jobs=json.loads((b/'jobs.json').read_text())
assert set(jobs)=={str(i) for i in range(2,10)}
states={k:call('core.get_jobs',[['id','=',j]])[0]['state'] if j is not None else 'NOT_SUBMITTED' for k,j in jobs.items()}
if any(x!='SUCCESS' for x in states.values()):
 print(json.dumps({'accepted':False,'jobs':states}));raise SystemExit()
def z(p,d):return subprocess.check_output(['/usr/sbin/zfs','get','-Hp','-o','value',p,d],text=True,stderr=subprocess.PIPE).strip()
for x in v['rows']:
 d='caladan/enterprise/arrakis-recovery/production/'+x['relative']
 assert z('guid',d+'@'+v['snapshot'])==x['guid'],'Snapshot mismatch'
 assert z('encryptionroot',d)=='caladan' and z('keystatus',d)=='available' and z('readonly',d)=='on','Encryption/read-only check failed'
assert call('pool.query',[['name','=','caladan']])[0]['status']=='ONLINE'
guard=json.loads(pathlib.Path('/var/run/daemon-arrakis-replication-guard.json').read_text())
import time
assert guard['state']=='healthy' and time.time()-guard['checked_at']<180
schedules=[];changed=[]
try:
 for i in range(2,10):
  schedule={'minute':str((i-2)*5),'hour':'1','dom':'*','month':'*','dow':'*','begin':'00:00','end':'23:59'}
  call('replication.update',i,{'auto':True,'schedule':schedule});changed.append(i)
  x=call('replication.query',[['id','=',i]])[0]
  assert x['enabled'] and x['auto'] and x['schedule']['hour']=='1' and not x['allow_from_scratch'] and x['retention_policy']=='NONE' and not x['properties'] and x['encryption']
  schedules.append({'task_id':i,'hour':1,'minute':int(schedule['minute'])})
except Exception:
 for i in changed:call('replication.update',i,{'auto':False,'schedule':None})
 raise
receipt={'accepted':True,'verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'snapshot':v['snapshot'],'dataset_count':len(v['rows']),'matching_snapshot_guids':len(v['rows']),'jobs':states,'estimated_incremental_bytes':v['estimated_bytes'],'independent_target_encryption':True,'target_readonly':True,'capacity_guard':'healthy','daily_schedules':schedules,'timezone':call('system.general.config')['timezone'],'retention':'existing_history_preserved','source_originals_deleted':False,'restore_test_performed':False,'scheduled_execution_observed':False}
(b/'acceptance.json').write_text(json.dumps(receipt));(b/'acceptance.json').chmod(0o600)
print(json.dumps(receipt))
'''
r=a.run(code,timeout=90)
if r.get('accepted'):(B/'production-recovery-acceptance.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r))
