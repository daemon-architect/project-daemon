#!/usr/bin/python3
"""Require the navigation timer in the existing exact media-host observer target."""
import argparse,copy,hashlib,json,os,pathlib,stat,tempfile,time
CONFIG=pathlib.Path('/etc/daemon/autonomy-targets.json')
TARGET='MEDIA-OPS-01'
TIMER='daemon-media-navigation-health.timer'
def plan(value):
 if not isinstance(value,list) or not 1<=len(value)<=64 or not all(isinstance(x,dict) and isinstance(x.get('name'),str) for x in value):raise ValueError('Invalid registry')
 if len({x['name'] for x in value})!=len(value):raise ValueError('Duplicate target')
 rows=[x for x in value if x['name']==TARGET]
 if len(rows)!=1:raise ValueError('Exact media operations target required')
 timers=rows[0].get('timers')
 if not isinstance(timers,list) or not all(isinstance(x,str) and x.endswith('.timer') for x in timers) or len(timers)>512:raise ValueError('Invalid timer registry')
 result=copy.deepcopy(value)
 if TIMER in timers:return result,False
 next(x for x in result if x['name']==TARGET)['timers']=sorted([*timers,TIMER]);return result,True

def main(argv=None):
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--expected-current-sha256',required=True);a=p.parse_args(argv)
 if os.geteuid()!=0:raise PermissionError('Root required')
 st=CONFIG.lstat();before=CONFIG.read_bytes();digest=lambda b:hashlib.sha256(b).hexdigest()
 if not stat.S_ISREG(st.st_mode) or st.st_uid!=0 or st.st_mode&0o077 or digest(before)!=a.expected_current_sha256:raise ValueError('Protected source changed')
 value,changed=plan(json.loads(before))
 if not changed:print(json.dumps({'already_registered':True,'changed':False}));return
 checkpoint=pathlib.Path('/var/backups/daemon')/('autonomy-navigation-'+str(time.time_ns())+'.json');fd=os.open(checkpoint,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,'wb') as f:f.write(before);f.flush();os.fsync(f.fileno())
 raw=(json.dumps(value,indent=2)+'\n').encode();fd,name=tempfile.mkstemp(prefix='.navigation-timer-',dir=CONFIG.parent)
 try:
  os.fchmod(fd,st.st_mode&0o777);os.fchown(fd,st.st_uid,st.st_gid)
  with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
  now=CONFIG.lstat()
  if (now.st_ino,now.st_dev)!=(st.st_ino,st.st_dev) or digest(CONFIG.read_bytes())!=a.expected_current_sha256:raise ValueError('Concurrent registry change; no overwrite')
  os.replace(name,CONFIG)
 finally:
  if os.path.exists(name):os.unlink(name)
 print(json.dumps({'registered':True,'target_count':len(value),'checkpoint':checkpoint.name,'registry_sha256':digest(raw),'other_fields_preserved':True,'observer_restart':False}))
if __name__=='__main__':main()
