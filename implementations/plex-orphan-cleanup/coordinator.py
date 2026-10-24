#!/usr/bin/python3
"""Fixed cleanup orchestration. All secrets stay on their owning hosts."""
import fcntl,json,pathlib,subprocess,time
STATE=pathlib.Path('/opt/daemon/state/phoenix/plex-orphan-cleanup.json')
def remote(host,args,data=None,timeout=180):
 p=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=8','root@'+host,*args],input=json.dumps(data) if data is not None else None,capture_output=True,text=True,timeout=timeout)
 if p.returncode:raise RuntimeError('Required cleanup host or evidence unavailable')
 return json.loads(p.stdout) if p.stdout.strip() else {}
def main():
 with STATE.with_suffix('.lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);out={'observed_at':time.time(),'state':'held','plex':{'state':'held','reason':'Awaiting complete Plex inventory'}}
  try:
   remote('192.168.70.26',['systemctl','start','--no-block','daemon-encrypted-archive-cleanup.service'],timeout=20);out['archive']='requested'
  except Exception:out['archive']='unavailable'
  try:
   inventory=remote('192.168.20.25',['/usr/bin/python3','/usr/local/sbin/daemon-plex-orphan-inventory'],timeout=90)
   out['plex']=remote('192.168.20.26',['/usr/bin/python3','/usr/local/sbin/daemon-plex-orphan-cleanup'],inventory,timeout=180);out['state']=out['plex']['state']
   marker=STATE.with_suffix('.last-scan')
   last=float(marker.read_text()) if marker.exists() else 0
   if out['plex'].get('candidates',0)>0 and time.time()-last>21600:
    remote('192.168.20.25',['/usr/bin/python3','/usr/local/sbin/daemon-plex-orphan-refresh'],timeout=45);marker.write_text(str(time.time()));marker.chmod(0o600);out['scan_requested']=True
  except Exception:out['reason']='Plex evidence collection or storage-owner cleanup result is unavailable; inspect the storage-owner receipt before assuming whether files were removed.'
  out['finished_at']=time.time();tmp=STATE.with_suffix('.tmp');tmp.write_text(json.dumps(out));tmp.chmod(0o644);tmp.replace(STATE)
  print(json.dumps({k:out[k] for k in ['observed_at','state','archive','finished_at']}))
if __name__=='__main__':main()
