"""Enable supported manager self-inventory/scanning with persistent override and rollback."""
import pathlib,json,subprocess,shutil,time,re

def apply():
 key='vulnerability-detection.disable_scan_manager';p=pathlib.Path('/var/ossec/etc/local_internal_options.conf');before=p.read_bytes()
 default=pathlib.Path('/var/ossec/etc/internal_options.conf').read_text()
 assert re.search(r'^'+re.escape(key)+r'=1$',default,re.M)
 assert not re.search(r'^'+re.escape(key)+r'=',before.decode(),re.M),'Review existing override'
 cp=pathlib.Path('/var/lib/daemon/security-hardening')/('manager-self-scan-'+str(time.time_ns()));cp.mkdir(parents=True,mode=0o700);shutil.copy2(p,cp/p.name)
 try:
  p.write_bytes(before+b'\n# Include the manager in enterprise inventory and vulnerability analysis.\n'+key.encode()+b'=0\n')
  assert subprocess.run(['/var/ossec/bin/wazuh-modulesd','-t'],capture_output=True,timeout=30).returncode==0,'Module configuration invalid'
  assert subprocess.run(['systemctl','restart','wazuh-manager'],capture_output=True,timeout=120).returncode==0,'Manager restart failed'
 except Exception:
  p.write_bytes(before);subprocess.run(['systemctl','restart','wazuh-manager'],capture_output=True,timeout=120);raise
 return {'self_scan_enabled':True,'persistent_override':True,'configuration_valid':True,'manager_active':subprocess.run(['systemctl','is-active','wazuh-manager'],capture_output=True,text=True).stdout.strip()=='active','checkpoint':str(cp),'observed_at':time.time()}
if __name__=='__main__':print(json.dumps(apply()))
