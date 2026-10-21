"""Advance a new transition by at most one native task; never retry active jobs."""
import importlib.util,json
s=importlib.util.spec_from_file_location('a','/home/operator/daemon-ops/caladan-migration/access.py');a=importlib.util.module_from_spec(s);s.loader.exec_module(a)
print(json.dumps(a.run(a.PRE+'''
import pathlib,json,time,fcntl,os
b=pathlib.Path('/home/truenas_admin/.daemon-production-recovery-transition')
with (b/'dispatch.lock').open('a') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 jobs=json.loads((b/'jobs.json').read_text());assert set(jobs)=={str(i) for i in range(2,10)}
 states={k:call('core.get_jobs',[['id','=',v]])[0]['state'] if v is not None else 'NOT_SUBMITTED' for k,v in jobs.items()}
 if any(v not in ['SUCCESS','NOT_SUBMITTED'] for v in states.values()):
  print(json.dumps({'launched':False,'states':states}));raise SystemExit()
 pending=[int(k) for k,v in states.items() if v=='NOT_SUBMITTED']
 if not pending:
  print(json.dumps({'launched':False,'all_success':True}));raise SystemExit()
 guard=json.loads(pathlib.Path('/var/run/daemon-arrakis-replication-guard.json').read_text())
 assert guard['state']=='healthy' and time.time()-guard['checked_at']<180
 i=min(pending);task=call('replication.query',[['id','=',i]])[0]
 assert task['enabled'] and not task['auto'] and task['state']['state'] not in ['RUNNING','HOLD']
 assert task['encryption'] and not task['allow_from_scratch'] and task['retention_policy']=='NONE'
 job=call('replication.run',i);jobs[str(i)]=job
 p=b/'jobs.tmp';p.write_text(json.dumps(jobs));p.chmod(0o600);os.replace(p,b/'jobs.json')
 print(json.dumps({'launched':True,'task_id':i,'job_id':job}))
''',timeout=45)))
