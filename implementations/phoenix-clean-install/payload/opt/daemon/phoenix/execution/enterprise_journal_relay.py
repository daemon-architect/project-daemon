"""Observe native Enterprise TLS logging; do not duplicate or forward journal records."""
import json,os,shlex,subprocess,time
from pathlib import Path
ROOT=Path('/opt/daemon/state/phoenix')
def main():
 rows=[]
 code="import pathlib,subprocess,json;p=pathlib.Path('/etc/rsyslog.d/10-daemon-tls-forward.conf');a=subprocess.run(['systemctl','is-active','--quiet','rsyslog']).returncode==0;s=p.read_text() if p.exists() else '';print(json.dumps({'active':a,'configured':all(v in s for v in ['6514','x509/name','daemon-log-01.daemon.home.arpa'])}))"
 for name,ip,vmid in [('ctrl-01',None,523),('mon-01','192.168.80.22',522)]:
  try:
   cmd=['python3','-c',code] if ip is None else ['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=5','root@'+ip,'python3 -c '+shlex.quote(code)]
   p=subprocess.run(cmd,capture_output=True,text=True,timeout=12);v=json.loads(p.stdout)
   rows.append({'hostname':name,'vmid':vmid,'status':'native-tls-forwarding' if p.returncode==0 and v['active'] and v['configured'] else 'collection-or-transport-unavailable','records':None})
  except Exception:rows.append({'hostname':name,'vmid':vmid,'status':'collection-or-transport-unavailable','records':None})
 data={'observed_at':time.time(),'coverage':rows,'route':'Native journals -> verified mutual TLS LOG-01 -> mutual TLS Security Onion','limits':['This check verifies sender configuration and service health; it does not count indexed events','Native rsyslog collects journals with bounded persistent forwarding queues','Range and Sandbox transport is outside this Enterprise-only change']}
 p=ROOT/'enterprise-journal-current.json';tmp=p.with_suffix('.relay.tmp');tmp.write_text(json.dumps(data));tmp.chmod(0o640);os.replace(tmp,p)
if __name__=='__main__':main()
