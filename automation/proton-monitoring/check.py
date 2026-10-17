#!/usr/local/bin/python3
"""Observe active Proton wg4 health without storing provider credentials or addresses."""
import json,re,subprocess,time

def assess(data,now):
 v=data.get('vpn_egress') or {}
 try:age=now-float(data['observed_at']);handshake=float(v['handshake_age_seconds'])
 except (KeyError,TypeError,ValueError):return 2,'Proton wg4: monitoring evidence unavailable'
 if not data.get('available') or not v.get('available') or not 0<=age<=45:
  return 2,'Proton wg4: monitoring evidence unavailable or stale'
 healthy=v.get('proton_reachable') is True and v.get('interface_up') is True and v.get('tunnel_probe_passed') is True and 0<=handshake<180
 if not healthy:return 1,'Proton wg4: tunnel unavailable or verification failed; inspect Phoenix acquisition safety status'
 server=(v.get('location') or {}).get('server','')
 label=server if isinstance(server,str) and re.fullmatch(r'[A-Z]{2}(?:-[A-Z]{2})?#\d+',server) else 'active profile'
 warning='; latency warning' if v.get('gateway_status')=='Latency' else ''
 return 0,'Proton wg4: online; '+label+'; fresh handshake and tunnel probe passed'+warning

def main():
 try:
  p=subprocess.run(['/usr/local/bin/php','/usr/local/sbin/daemon-phoenix-observe.php'],capture_output=True,text=True,timeout=25)
  if p.returncode:raise ValueError()
  code,message=assess(json.loads(p.stdout),time.time())
 except Exception:code,message=2,'Proton wg4: monitoring check could not complete'
 print(message);return code
if __name__=='__main__':raise SystemExit(main())
