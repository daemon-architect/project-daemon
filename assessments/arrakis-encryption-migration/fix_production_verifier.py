"""Update the read-only metadata verifier and its native pinned cron atomically with rollback."""
import sys,json,hashlib,shlex,time
from pathlib import Path
sys.path.insert(0,'/home/operator/daemon-ops/caladan-migration');import access
B=Path(__file__).parent
worker=r'''import pathlib,json,hashlib,shlex,time
from truenas_api_client import Client
p=pathlib.Path('/mnt/caladan/enterprise/operations/arrakis-migration/completion_verifier.py');s=SOURCE;compile(s,str(p),'exec')
with Client(log_py_exceptions=False) as c:
 jobs=c.call('cronjob.query',[['description','=','Arrakis migration metadata acceptance check']]);assert len(jobs)==1
 j=jobs[0];assert j['enabled'] and j['schedule']['minute']=='*/5'
 cp=p.parent/('verifier-before-production-'+str(time.time_ns()));cp.mkdir(mode=0o700)
 (cp/'completion_verifier.py').write_bytes(p.read_bytes());(cp/'cron-command.json').write_text(json.dumps({'id':j['id'],'command':j['command']}));(cp/'cron-command.json').chmod(0o600)
 command='python3 -c '+shlex.quote("import pathlib,hashlib;p=pathlib.Path("+repr(str(p))+");b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=="+repr(hashlib.sha256(s.encode()).hexdigest())+";exec(compile(b,str(p),'exec'))")
 try:
  p.write_text(s);p.chmod(0o600);c.call('cronjob.update',j['id'],{'command':command})
 except Exception:
  p.write_bytes((cp/'completion_verifier.py').read_bytes());c.call('cronjob.update',j['id'],{'command':j['command']});raise
 # Read-only verifier; execute exact new source now, leaving recurring schedule intact.
 exec(compile(s,str(p),'exec'),{'__name__':'__main__'})
'''.replace('SOURCE',repr((B/'completion_verifier.py').read_text()))
code=access.PRE+'''
import pathlib,hashlib,shlex,time
s=WORKER;p=pathlib.Path('/home/truenas_admin/.daemon-production-recovery-transition/install-verifier.py');p.write_text(s);p.chmod(0o600)
command='python3 -c '+shlex.quote('import pathlib,hashlib;p=pathlib.Path('+repr(str(p))+');b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='+repr(hashlib.sha256(s.encode()).hexdigest())+';exec(compile(b,str(p),"exec"))')
j=call('cronjob.create',{'user':'root','command':command,'description':'Install production-aware recovery metadata verifier','enabled':False,'stdout':False,'stderr':False})
try:
 job=call('cronjob.run',j['id'])
 for _ in range(30):
  state=call('core.get_jobs',[['id','=',job]])[0]['state']
  if state not in ['RUNNING','WAITING']:break
  time.sleep(1)
 assert state=='SUCCESS','Verifier installation job failed or timed out'
 print(pathlib.Path('/var/run/daemon-arrakis-verification.json').read_text())
finally:call('cronjob.delete',j['id'])
'''.replace('WORKER',repr(worker))
r=access.run(code,timeout=60);(B/'production-metadata-verification.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
