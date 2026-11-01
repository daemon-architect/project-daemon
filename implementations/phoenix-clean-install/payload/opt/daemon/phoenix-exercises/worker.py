#!/usr/bin/python3
"""Fixed-target Range exercise executor. Never accepts commands, paths or VMIDs."""
import pathlib,json,time,subprocess,shlex,fcntl,grp,os
from exercise_api import validate
from retention import maintain
ROOT=pathlib.Path('/var/lib/phoenix-exercises');GID=grp.getgrnam('phoenix-web').gr_gid
GUEST="""import importlib.util,json,sys
sys.path.insert(0,'/opt/daemon/owasp')
s=importlib.util.spec_from_file_location('academy','/opt/daemon/owasp/academy.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
print(json.dumps(m.control(json.loads(sys.argv[1]))))
"""
def save(p,d):
 t=p.with_suffix('.tmp');t.write_text(json.dumps(d));os.chown(t,0,GID);t.chmod(0o640);t.replace(p)
def execute(v):
 command=['qm','guest','exec','620','--','runuser','-u','daemon-exercises','--','python3','-c',GUEST,json.dumps(v)]
 r=subprocess.run(['ssh','-F','/dev/null','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=5','root@192.168.80.10',shlex.join(command)],capture_output=True,text=True,timeout=35)
 if r.returncode or len(r.stdout)>512000:raise RuntimeError()
 d=json.loads(r.stdout)
 if d.get('exitcode')!=0:raise RuntimeError()
 return json.loads(d['out-data'])
def observe(run):
 command=['qm','guest','exec','670','--','python3','/usr/local/sbin/daemon-owasp-evidence',json.dumps({k:run[k] for k in ['id','exercise','events']})]
 r=subprocess.run(['ssh','-F','/dev/null','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=5','root@192.168.80.10',shlex.join(command)],capture_output=True,text=True,timeout=35)
 if r.returncode:raise RuntimeError()
 v=json.loads(r.stdout)
 if v.get('exitcode')!=0:raise RuntimeError()
 return json.loads(v['out-data'])
def main():
 with (ROOT/'lock').open('a') as lock:
  try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:return
  for p in sorted((ROOT/'requests').glob('*.json'))[:1]:
   ident=p.stem
   if len(ident)!=32 or any(c not in '0123456789abcdef' for c in ident):continue
   result={'id':ident,'state':'failed','finished_at':time.time()}
   try:
    if p.is_symlink() or p.stat().st_size>4096:raise ValueError()
    job=json.loads(p.read_text());v=validate(job['request'])
    if not 0<=time.time()-job['requested_at']<180:raise ValueError()
    save(ROOT/'results'/(ident+'.json'),{'id':ident,'state':'running'})
    data=execute(v);result.update(state='completed',response=data,action=v['action'])
    run=data if 'exercise' in data and 'id' in data else execute({'action':'status','run':v['run']})
    try:
     run['external_wazuh']=observe(run) if run['exercise']=='logging' else {'available':False,'applicable':False,'error':'External detection acceptance is defined for the logging exercise; this exercise records fixture evidence.'}
    except Exception:run['external_wazuh']={'available':False,'error':'Lab Wazuh evidence unavailable; fixture result is independent.'}
    save(ROOT/'runs'/(run['id']+'.json'),run)
   except Exception:result['error']='Range exercise unavailable or request expired. Check target power and guest-agent health; no forced restart was performed.'
   result['finished_at']=time.time();save(ROOT/'results'/(ident+'.json'),result);p.unlink(missing_ok=True)
   with (ROOT/'audit.jsonl').open('a') as f:f.write(json.dumps({k:v for k,v in result.items() if k!='response'})+'\n')
  maintain(ROOT,folders=('runs','results'))
if __name__=='__main__':main()
