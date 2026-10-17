"""Approved HTTPS exit measurement, published only with live wg4 state proof."""
import hashlib,ipaddress,json,os,random,subprocess,time
from pathlib import Path
import proton_egress_supervisor as supervisor
TARGET=Path('/opt/daemon/state/phoenix/proton-exit-measurement.json')
HOLD=Path('/var/lib/phoenix-proton-profiles/activation-hold.json')
def observe():
 p=supervisor.ssh('192.168.80.1',timeout=18,key=supervisor.KEY)
 if p.returncode:raise ValueError()
 d=json.loads(p.stdout);v=d.get('vpn_egress') or {}
 if not d.get('available') or not 0<=time.time()-float(d.get('observed_at',0))<=45 or v.get('proton_reachable') is not True or not v.get('peer_identity') or HOLD.exists():raise ValueError()
 return v
def main():
 result={'status':'unverified','observed_at':time.time()}
 try:
  before=observe();used={x.get('local_port') for x in before.get('exit_probe_states',[])};port=random.choice([x for x in range(49210,49260) if x not in used])
  p=subprocess.run(['curl','--noproxy','*','--proto','=https','--tlsv1.2','-4','--fail','--silent','--max-time','8','--max-filesize','128','--local-port',str(port),'--write-out','\n%{remote_ip}\n%{local_port}','https://api.ipify.org'],capture_output=True,text=True,timeout=10)
  if p.returncode:raise ValueError()
  address,remote,actual=p.stdout.strip().splitlines();ip=ipaddress.ip_address(address.strip())
  if ip.version!=4 or not ip.is_global or int(actual)!=port:raise ValueError()
  after=observe();digest=hashlib.sha256(remote.strip().encode()).hexdigest()
  proofs=after.get('exit_probe_states') or []
  if before['peer_identity']!=after['peer_identity'] or not any(x.get('local_port')==port and x.get('remote_digest')==digest and x.get('route_verified') is True and x.get('route_interface')=='wg4' for x in proofs):raise ValueError()
  result={'status':'verified','observed_at':time.time(),'address':str(ip),'peer_identity':after['peer_identity'],'route_interface':'wg4','route_verified':True}
 except Exception:pass
 tmp=TARGET.with_suffix('.pending');tmp.write_text(json.dumps(result));tmp.chmod(0o600);os.replace(tmp,TARGET)
 print(json.dumps({'exit_measurement':result['status']}))
if __name__=='__main__':main()
