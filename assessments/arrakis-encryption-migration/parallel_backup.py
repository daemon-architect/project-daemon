"""Split independent dataset replication streams without resetting existing data."""
import json,sys,time,hashlib
from pathlib import Path
sys.path.insert(0,'/home/operator/daemon-ops/caladan-migration');import access
root=Path(__file__).parent
worker=r'''import pathlib,json,time,os,signal
from truenas_api_client import Client
prefix='caladan/enterprise/arrakis-recovery/production/'
result={'started_at':time.time(),'state':'preparing','signalled_receivers':[]}
def save():
 p=pathlib.Path(RESULT);p.write_text(json.dumps(result));p.chmod(0o644)
try:
 with Client(log_py_exceptions=False) as c:
  rows=c.call('replication.query');task=next(x for x in rows if x['id']==2)
  assert task['name']=='Arrakis encrypted recovery copy' and task['allow_from_scratch'] is False
  assert task['retention_policy']=='NONE' and task['target_dataset']==prefix.rstrip('/')
  jobs=[j for j in c.call('core.get_jobs',[['method','=','replication.run']]) if j['state']=='RUNNING' and j['arguments'][0]==2];assert len(jobs)==1
  original=jobs[0]['id'];result['previous_job_id']=original
  c.call('replication.update',2,{'speed_limit':None,'source_datasets':['Datastore00/BACKUP'],'target_dataset':prefix+'BACKUP'})
  result['state']='ending_old_rate_session';save()
  deadline=time.time()+150
  while time.time()<deadline:
   j=c.call('core.get_jobs',[['id','=',original]])[0]
   if j['state'] not in ['RUNNING','WAITING']:break
   for p in pathlib.Path('/proc').iterdir():
    if not p.name.isdigit():continue
    try:a=[x for x in (p/'cmdline').read_bytes().decode().split('\0') if x]
    except (OSError,UnicodeError):continue
    if len(a)>2 and os.path.basename(a[0])=='zfs' and a[1] in ['recv','receive'] and a[-1].startswith(prefix):
     assert '-s' in a,'Refusing to interrupt non-resumable receiver'
     pid=int(p.name)
     if pid not in result['signalled_receivers']:
      fd=os.pidfd_open(pid)
      try:
       current=[x for x in (p/'cmdline').read_bytes().decode().split('\0') if x]
       if current==a:signal.pidfd_send_signal(fd,signal.SIGTERM);result['signalled_receivers'].append(pid);save()
      finally:os.close(fd)
   time.sleep(2)
  assert j['state'] not in ['RUNNING','WAITING'],'Old native retry loop has not ended'
  import subprocess
  q=subprocess.run(['zfs','get','-H','-o','value','-r','receive_resume_token',prefix.rstrip('/')],capture_output=True,text=True,check=True)
  result['partial_receive_resumable']=any(x.strip() not in ['','-'] for x in q.stdout.splitlines())
  assert result['partial_receive_resumable'],'No resumable token: inspect before starting'
  task=c.call('replication.query',[['id','=',2]])[0];assert task['speed_limit'] is None
  if not task['enabled']:c.call('replication.update',2,{'enabled':True})
  result['tasks']=[{'dataset':'BACKUP','task_id':2,'job_id':c.call('replication.run',2)}];save()
  for name in ['MEDIA','TIME_MACHINE_X','VM','ISO','daemon-logs','HOME','DATA']:
   config={'name':'Arrakis encrypted recovery copy: '+name,'direction':'PULL','transport':'SSH','ssh_credentials':task['ssh_credentials']['id'],'sudo':False,'source_datasets':['Datastore00/'+name],'target_dataset':prefix+name,'recursive':True,'properties':True,'properties_exclude':['mountpoint'],'encryption':True,'encryption_inherit':True,'name_regex':'.*','auto':False,'retention_policy':'NONE','readonly':'SET','allow_from_scratch':False,'speed_limit':None,'retries':3,'logging_level':'INFO','enabled':True}
   assert not c.call('replication.query',[['name','=',config['name']]]),'Task already exists; inspect before retry'
   new=c.call('replication.create',config)
   result['tasks'].append({'dataset':name,'task_id':new['id'],'job_id':c.call('replication.run',new['id'])});save()
  result['state']='parallel_tasks_started';result['finished_at']=time.time();save()
except Exception as e:result.update(state='needs_review',error_type=type(e).__name__);save()
'''
code=access.PRE+'\nworker='+repr(worker)+'\n'+r'''
import pathlib,tempfile,hashlib,shlex
stage=pathlib.Path(tempfile.mkdtemp(prefix='daemon-migration-parallel-'));p=stage/'worker.py';s=worker.replace('RESULT',repr(str(stage/'result.json')));p.write_text(s)
command='python3 -c '+shlex.quote("import pathlib,hashlib; p=pathlib.Path("+repr(str(p))+"); b=p.read_bytes(); assert hashlib.sha256(b).hexdigest()=="+repr(hashlib.sha256(s.encode()).hexdigest())+";exec(compile(b,str(p),'exec'))")
j=call('cronjob.create',{'user':'root','command':command,'description':'Split migration into independent dataset streams','enabled':False,'stdout':False,'stderr':False});run=call('cronjob.run',j['id']);print(json.dumps({'stage':str(stage),'cron':j['id'],'worker_job':run}))
'''
r=access.run(code);(root/'parallel-control.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
