"""Extend the existing local audit rule; preserve vendor rules and existing keys."""
import pathlib,subprocess,json,time,shutil
OLD='^(perm_mod|delete|access|mounts|perm_chng|usermod|user_emulation|kernel_modules)$'
NEW=OLD[:-2]+'|sudo_log_file)$'
def revised(source):
 assert source.count(OLD)==1 and NEW not in source,'Unexpected rule predecessor'
 return source.replace(OLD,NEW)
def apply():
 p=pathlib.Path('/var/ossec/etc/rules/daemon_audit_user_action_rules.xml');old=p.read_text();new=revised(old)
 cp=pathlib.Path('/var/lib/daemon/security-hardening')/('sudo-detection-'+str(time.time_ns()));cp.mkdir(parents=True,mode=0o700);shutil.copy2(p,cp/p.name)
 fixture='type=SYSCALL msg=audit(1792843600.001:123): arch=c000003e syscall=257 success=yes exit=3 a0=ffffff9c a1=0 a2=241 a3=1b6 items=1 ppid=1 pid=123 auid=0 uid=0 gid=0 euid=0 suid=0 fsuid=0 egid=0 sgid=0 fsgid=0 tty=(none) ses=1 comm="sudo" exe="/usr/bin/sudo" key="KEY"'
 try:
  p.write_text(new)
  subprocess.run(['/var/ossec/bin/wazuh-analysisd','-t'],check=True,capture_output=True,timeout=30)
  for key,expected in [('sudo_log_file',True),('kernel_modules',True),('perm_mod',True),('unrelated-probe',False)]:
   r=subprocess.run(['/var/ossec/bin/wazuh-logtest'],input=fixture.replace('KEY',key)+'\n',capture_output=True,text=True,timeout=30)
   assert ("id: '120561'" in r.stdout+r.stderr)==expected,'Rule regression failed'
  subprocess.run(['systemctl','restart','wazuh-manager'],check=True,capture_output=True,timeout=120)
  assert all(subprocess.run(['systemctl','is-active','--quiet',u],capture_output=True).returncode==0 for u in ['wazuh-manager','wazuh-indexer','filebeat'])
 except BaseException:
  shutil.copy2(cp/p.name,p);subprocess.run(['systemctl','restart','wazuh-manager'],capture_output=True,timeout=120);raise
 return {'checked_at':time.time(),'rule_id':'120561','positive_cases':3,'unrelated_key_rejected':True,'vendor_rules_changed':False,'manager_services_active':True,'checkpoint':str(cp)}
if __name__=='__main__':print(json.dumps(apply()))
