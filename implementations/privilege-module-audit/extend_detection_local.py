import pathlib,json,subprocess,time,shutil
p=pathlib.Path('/var/ossec/etc/rules/daemon_audit_user_action_rules.xml');old=p.read_text();needle='perm_mod|delete|access|mounts|perm_chng|usermod';assert old.count(needle)==1
new=old.replace(needle,needle+'|user_emulation|kernel_modules');cp=pathlib.Path('/var/lib/daemon/security-hardening')/('privilege-detection-'+str(time.time_ns()));cp.mkdir(parents=True,mode=0o700);shutil.copy2(p,cp/p.name)
fixture='type=SYSCALL msg=audit(1792716000.001:123): arch=c000003e syscall=59 success=yes exit=0 a0=0 a1=0 a2=0 a3=0 items=1 ppid=1 pid=123 auid=1000 uid=1000 gid=1000 euid=0 suid=0 fsuid=0 egid=0 sgid=0 fsgid=0 tty=(none) ses=1 comm="kmod" exe="/usr/bin/kmod" key="KEY"'
try:
 p.write_text(new)
 subprocess.run(['/var/ossec/bin/wazuh-analysisd','-t'],check=True,capture_output=True,timeout=30)
 for key,expected in [('user_emulation',True),('kernel_modules',True),('perm_mod',True),('unrelated-probe',False)]:
  r=subprocess.run(['/var/ossec/bin/wazuh-logtest'],input=fixture.replace('KEY',key)+'\n',capture_output=True,text=True,timeout=30)
  assert ("id: '120561'" in r.stdout+r.stderr)==expected,'Rule regression failure'
 subprocess.run(['systemctl','restart','wazuh-manager'],check=True,capture_output=True,timeout=120)
except Exception:
 shutil.copy2(cp/p.name,p);subprocess.run(['systemctl','restart','wazuh-manager'],capture_output=True,timeout=120);raise
print(json.dumps({'checkpoint':str(cp),'rule_id':'120561','positive_cases':3,'negative_case_passed':True,'vendor_rules_changed':False,'manager_active':subprocess.run(['systemctl','is-active','--quiet','wazuh-manager']).returncode==0}))
