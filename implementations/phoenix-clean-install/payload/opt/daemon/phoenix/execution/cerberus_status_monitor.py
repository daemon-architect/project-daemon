"""Read-only Cerberus observations; no wake or control commands."""
import json,os,subprocess,time,sys
from pathlib import Path
sys.path.insert(0,'/opt/daemon/phoenix/api')
import alert_details
ROOT=Path('/opt/daemon/state/phoenix')
def collect(address,key,filename):
 target=ROOT/filename
 try:
  p=subprocess.run(['ssh','-F','/dev/null','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=5','-o','IdentitiesOnly=yes','-i',key,'root@'+address],capture_output=True,text=True,timeout=20)
  if p.returncode or len(p.stdout)>512000:raise RuntimeError('Observation unavailable')
  d=json.loads(p.stdout);assert d.get('available');d=alert_details.redact(d)
  if filename=='infrastructure-security-current.json':
   try:
    n=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=5','root@192.168.80.21','/usr/local/libexec/daemon-network-wazuh-coverage'],capture_output=True,text=True,timeout=12)
    assert n.returncode==0 and len(n.stdout)<64000
    d['network_coverage']=json.loads(n.stdout)
   except Exception:d['network_coverage']={'available':False,'sources':[],'error':'LOG source counters unavailable'}
 except Exception:
  try:d=json.loads(target.read_text())
  except Exception:d={}
  d.update(available=False,attempted_at=time.time(),error='Read-only status collection unavailable; previous observations retained')
 if filename=='infrastructure-security-current.json':
  try:d['vulnerability_assessment']=json.loads((ROOT/'enterprise-vulnerabilities-current.json').read_text())
  except Exception:d['vulnerability_assessment']={'available':False,'state':'unavailable','hosts':[]}
  import coverage_health
  try:inventory=json.loads((ROOT/'inventory-current.json').read_text())
  except Exception:inventory={}
  try:d['coverage_remediation']=json.loads((ROOT/'coverage-remediation-current.json').read_text())
  except Exception:d['coverage_remediation']={'available':False,'hosts':[]}
  d['coverage_health']=coverage_health.evaluate(d,inventory)
  import vulnerability_health
  d['vulnerability_health']=vulnerability_health.evaluate(d.get('vulnerability_assessment',{}))
  try:
   vd=subprocess.run(['ssh','-F','/dev/null','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=3','root@192.168.80.22','/usr/local/libexec/daemon-vulnerability-alerts'],input=json.dumps(d['vulnerability_health']),capture_output=True,text=True,timeout=6)
   assert vd.returncode==0 and len(vd.stdout)<4096
   d['vulnerability_notifications']=json.loads(vd.stdout)
  except Exception:d['vulnerability_notifications']={'available':False,'error':'Vulnerability notification route unavailable'}
  try:
   delivery=subprocess.run(['ssh','-F','/dev/null','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=3','root@192.168.80.22','/usr/local/libexec/daemon-coverage-alerts'],input=json.dumps(d['coverage_health']),capture_output=True,text=True,timeout=6)
   assert delivery.returncode==0 and len(delivery.stdout)<4096
   d['coverage_notifications']=json.loads(delivery.stdout)
  except Exception:d['coverage_notifications']={'available':False,'error':'Coverage notification route unavailable'}

 if filename=='cerberus-current.json':
  sys.path.insert(0,'/opt/daemon/phoenix-tools')
  import wireless
  try:wireless.ingest(d.get('wireless',{}))
  except Exception:wireless.history_failure()
 tmp=target.with_suffix('.tmp');tmp.write_text(json.dumps(d));tmp.chmod(0o640);os.replace(tmp,target)
def main():
 collect('192.168.80.1','/opt/daemon/secrets/cerberus-observer','cerberus-current.json')
 collect('192.168.80.24','/opt/daemon/secrets/infrastructure/wazuh-observer','infrastructure-security-current.json')
if __name__=='__main__':main()

import bandwidth
bandwidth.collect()
