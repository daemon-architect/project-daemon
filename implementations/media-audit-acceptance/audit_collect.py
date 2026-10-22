"""Connect existing auditd logs to Wazuh with validation and rollback."""
import pathlib,json,subprocess,time,shutil

def run(*args):return subprocess.run(args,capture_output=True,text=True,timeout=45)
def apply():
 p=pathlib.Path('/var/ossec/etc/ossec.conf');before=p.read_bytes()
 assert b'/var/log/audit/audit.log' not in before
 assert pathlib.Path('/var/log/audit/audit.log').exists()
 for f in ['agent.conf','merged.mg']:
  q=pathlib.Path('/var/ossec/etc/shared')/f
  assert not q.exists() or '/var/log/audit/audit.log' not in q.read_text(errors='replace')
 checkpoint=pathlib.Path('/var/lib/daemon/security-hardening')/('collector-'+str(time.time_ns()));checkpoint.mkdir(parents=True,mode=0o700);shutil.copy2(p,checkpoint/'ossec.conf')
 addition=b'\n<ossec_config>\n  <localfile>\n    <log_format>audit</log_format>\n    <location>/var/log/audit/audit.log</location>\n  </localfile>\n</ossec_config>\n'
 try:
  p.write_bytes(before+addition)
  assert run('/var/ossec/bin/wazuh-logcollector','-t').returncode==0,'Collector validation failed'
  assert run('systemctl','restart','wazuh-agent').returncode==0,'Agent restart failed'
  assert run('systemctl','is-active','wazuh-agent').stdout.strip()=='active'
 except Exception:
  p.write_bytes(before);run('systemctl','restart','wazuh-agent');raise
 return {'collector_validation':True,'agent_active':True,'audit_log_configured':True,'manager_ingestion_verified':False,'checkpoint':str(checkpoint),'observed_at':time.time()}
if __name__=='__main__':print(json.dumps(apply()))
