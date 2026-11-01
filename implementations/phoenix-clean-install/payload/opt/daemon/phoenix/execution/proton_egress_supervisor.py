#!/usr/bin/python3
"""Observe Cerberus Proton and publish a fail-closed media acquisition heartbeat."""
import json,os,subprocess,time,uuid,sys
sys.path.insert(0,'/opt/daemon/phoenix-proton-profiles')
from proton_location import resolve as resolve_location
from datetime import datetime,timezone
from pathlib import Path
from exit_identity import read as read_exit_identity
ROOT=Path('/opt/daemon/state/phoenix')
KEY='/opt/daemon/secrets/cerberus-observer'
GUESTS=['192.168.20.26','192.168.70.26']
def ssh(host,*args,timeout=12,input=None,key=None):
 cmd=['ssh','-F','/dev/null','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','IdentitiesOnly=yes','-o','ConnectTimeout=5']
 if key:cmd+=['-i',key]
 cmd+=['root@'+host,*args]
 return subprocess.run(cmd,input=input,capture_output=True,text=True,timeout=timeout)
def atomic(path,data):
 tmp=path.with_name(path.name+'.pending')
 tmp.write_text(json.dumps(data,separators=(',',':'))+'\n');tmp.chmod(0o640);os.replace(tmp,path)
def _main():
 now=time.time();status='unavailable';detail='Cerberus Proton status could not be verified';vpn={}
 try:
  p=ssh('192.168.80.1',timeout=18,key=KEY)
  if p.returncode:raise RuntimeError('observer SSH unavailable')
  d=json.loads(p.stdout);vpn=d.get('vpn_egress') or {}
  if not d.get('available') or not vpn.get('available') or now-float(d.get('observed_at',0))>45:raise RuntimeError('observer data unavailable or stale')
  if vpn.get('proton_reachable') is True:status='online';detail='Proton gateway reachable; media acquisition permitted'
  else:status='fallback';detail='Proton gateway unavailable; Internet uses ISP fallback; media acquisition paused'
 except Exception:pass
 if Path('/var/lib/phoenix-proton-profiles/activation-hold.json').exists():status='unavailable';detail='Profile activation safety hold; media acquisition paused'
 records=[]
 if vpn.get('location'):records.append({'peer_identity':vpn.get('peer_identity'),'location':vpn['location']})
 for path in sorted(Path('/var/lib/phoenix-proton-profiles/public').glob('*.json'))[:20]:
  try:
   if not path.is_symlink() and path.stat().st_size<=8192:records.append(json.loads(path.read_text()))
  except (OSError,ValueError):pass
 location=resolve_location(vpn.get('peer_identity'),records)
 if location:location={**location,'observed_at':now}
 record={'observed_at':now,'status':status,'proton_reachable':status=='online','wan_fallback_available':vpn.get('wan_fallback_available') is True,'gateway_status':vpn.get('gateway_status','Unknown'),'gateway_loss':vpn.get('gateway_loss'),'gateway_delay':vpn.get('gateway_delay'),'handshake_age_seconds':vpn.get('handshake_age_seconds'),'tunnel_probe_passed':vpn.get('tunnel_probe_passed'),'interface_up':vpn.get('interface_up'),'message':detail,'location':location,'management_vpn':'WG1 remains independent','media_acquisition':'permitted' if status=='online' else 'paused'}
 record['exit_identity']=read_exit_identity(vpn.get('peer_identity'),status=='online',now)
 previous={}
 target=ROOT/'proton-egress-current.json'
 try:previous=json.loads(target.read_text())
 except Exception:pass
 atomic(target,record)
 if previous.get('status')!=status:
  event={'event_id':str(uuid.uuid4()),'timestamp':datetime.now(timezone.utc).isoformat(),'host':'CERBERUS','component':'proton-egress','event_type':'proton-egress-failover','status':'resolved' if status=='online' else 'observing','state':status,'source':'daemon-proton-egress-supervisor','confidence':1.0 if status!='unavailable' else 0.0,'reason':detail,'data':{'impact':'Media acquisition paused; Plex playback and WG1 management remain available' if status!='online' else 'Media acquisition can resume','conditions':{'proton_reachable':status=='online','wan_fallback_available':record['wan_fallback_available']}}}
  with (ROOT/'events.jsonl').open('a') as f:f.write(json.dumps(event,separators=(',',':'))+'\n')
 marker=json.dumps({'observed_at':now,'proton_reachable':status=='online','gateway_status':record['gateway_status']},separators=(',',':'))
 writer="import sys,os; from pathlib import Path; p=Path('/run/daemon-media-proton.json'); q=p.with_suffix('.pending'); q.write_text(sys.stdin.read()); q.chmod(0o600); os.replace(q,p)"
 for host in GUESTS:
  try:
   p=ssh(host,'python3 -c '+__import__('shlex').quote(writer),timeout=12,input=marker)
   if p.returncode:raise RuntimeError('heartbeat delivery failed')
  except Exception:pass
 print(json.dumps({'status':status,'wan_fallback_available':record['wan_fallback_available'],'heartbeat_targets':len(GUESTS)}))
def main():
 import fcntl
 with (ROOT/'proton-supervisor.lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX)
  return _main()

if __name__=='__main__':main()
