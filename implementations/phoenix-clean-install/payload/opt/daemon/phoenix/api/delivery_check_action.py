"""Fixed manual trigger for delivery verification."""
import fcntl,json,os,pathlib,subprocess,time
STATE=pathlib.Path('/opt/daemon/state/phoenix/delivery-check-action.json');UNIT='daemon-media-pipeline-health.service'
def start():
 with STATE.with_suffix('.lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX)
  try:old=json.loads(STATE.read_text())
  except (OSError,ValueError):old={}
  now=time.time()
  if now-float(old.get('requested_at',0))<60:raise ValueError('Delivery check requested recently')
  p=subprocess.run(['systemctl','show',UNIT,'-p','LoadState','-p','ActiveState'],capture_output=True,text=True,check=True);fields=dict(x.split('=',1) for x in p.stdout.splitlines() if '=' in x)
  if fields.get('LoadState')!='loaded':raise RuntimeError('Delivery check coordinator unavailable')
  if fields.get('ActiveState') in ('active','activating','deactivating'):raise ValueError('Delivery check already running')
  subprocess.run(['systemctl','start','--no-block',UNIT],check=True,capture_output=True)
  result={'requested_at':now,'state':'accepted','target':'Media delivery verifier','unit':UNIT};tmp=STATE.with_suffix('.pending');tmp.write_text(json.dumps(result));tmp.chmod(0o600);os.replace(tmp,STATE)
  return {'accepted':True,'requested_at':now,'message':'Delivery verification requested. The scheduled checker also runs every two minutes. Refresh health after it finishes; missing files remain flagged and are not downloaded or deleted.'}
