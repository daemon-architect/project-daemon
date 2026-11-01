"""Authenticated fixed-target controls; no arbitrary commands or job deletion."""
import fcntl,json,os,pathlib,subprocess,time
STATE=pathlib.Path('/opt/daemon/state/phoenix/staging-action.json')
from site_bindings import staging_actions
def remote(command):
 r=subprocess.run(['ssh','-F','/dev/null','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','IdentitiesOnly=yes','-o','ConnectTimeout=5','root@192.168.20.26',command],capture_output=True,text=True,timeout=12)
 if r.returncode:raise RuntimeError('Media automation host is unavailable')
 return r.stdout

def start(action):
 actions=staging_actions()
 if action not in actions:raise ValueError('This staging worker is not configured')
 STATE.parent.mkdir(parents=True,exist_ok=True)
 fd=os.open(STATE.with_suffix('.lock'),os.O_WRONLY|os.O_CREAT|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as handle:
  fcntl.flock(handle,fcntl.LOCK_EX)
  try:prior=json.loads(STATE.read_text())
  except (OSError,ValueError):prior={}
  now=time.time()
  if now-prior.get('requested_at',0)<60:raise ValueError('An action was requested recently. Wait one minute.')
  unit=actions[action]
  p=dict(x.split('=',1) for x in remote('systemctl show '+unit+' -p LoadState -p ActiveState').splitlines() if '=' in x)
  if p.get('LoadState')!='loaded':raise ValueError('The worker is not installed.')
  if p.get('ActiveState') in ('activating','active','deactivating'):raise ValueError('This worker is already running.')
  # The existing worker verifies mounts, file identities and active-job exclusions.
  receipt={'requested_at':now,'action':action,'state':'requested'}
  tmp=STATE.with_suffix('.tmp');tmp.write_text(json.dumps(receipt));tmp.chmod(0o600);tmp.replace(STATE)
  remote('systemctl start --no-block '+unit)
  receipt['state']='accepted';tmp.write_text(json.dumps(receipt));tmp.chmod(0o600);tmp.replace(STATE)
  return {'accepted':True,'requested_at':now,'message':('Safe cleanup requested. Verification may defer it while an import is active.' if action=='cleanup' else 'Recovery check requested. Retry limits and disabled schedules remain respected.')+' The next health update will show the outcome.'}
