"""Validate a local audit-key detection before enabling it; preserve vendor rules."""
import pathlib,subprocess,json,time,os,re,grp
RULE='''<group name="daemon_security_configuration,audit,">
  <rule id="120560" level="5">
    <if_sid>80700,92600</if_sid>
    <field name="audit.key" type="pcre2">^(identity|ssh-config|audit-config|system-locale|time-change|scope|MAC-policy)$</field>
    <description>Security configuration changed: $(audit.key); review actor, process and affected path.</description>
    <group>configuration_change,</group>
  </rule>
</group>
'''
FIXTURE='type=SYSCALL msg=audit(1792593600.001:123): arch=c000003e syscall=257 success=yes exit=3 a0=ffffff9c a1=0 a2=241 a3=1b6 items=1 ppid=1 pid=123 auid=0 uid=0 gid=0 euid=0 suid=0 fsuid=0 egid=0 sgid=0 fsgid=0 tty=(none) ses=1 comm="python3" exe="/usr/bin/python3" key="audit-config"'
def apply():
 p=pathlib.Path('/var/ossec/etc/rules/daemon_audit_configuration_rules.xml');assert not p.exists()
 for base in ['/var/ossec/etc/rules','/var/ossec/ruleset/rules']:
  assert not any(re.search(r'id=[\"\x27]120560[\"\x27]',x.read_text()) for x in pathlib.Path(base).glob('*.xml'))
 checkpoint=pathlib.Path('/var/lib/daemon/security-hardening')/('audit-detection-'+str(time.time_ns()));checkpoint.mkdir(parents=True,mode=0o700)
 try:
  p.write_text(RULE);p.chmod(0o640);os.chown(p,0,grp.getgrnam('wazuh').gr_gid)
  assert subprocess.run(['/var/ossec/bin/wazuh-analysisd','-t'],capture_output=True,timeout=30).returncode==0
  test=subprocess.run(['/var/ossec/bin/wazuh-logtest'],input=FIXTURE+'\n',capture_output=True,text=True,timeout=30)
  assert "id: '120560'" in (test.stdout+test.stderr),'Positive detection test failed'
  negative=subprocess.run(['/var/ossec/bin/wazuh-logtest'],input=FIXTURE.replace('audit-config','unrelated-test')+'\n',capture_output=True,text=True,timeout=30)
  assert "id: '120560'" not in (negative.stdout+negative.stderr),'Unrelated key matched'
  assert subprocess.run(['systemctl','restart','wazuh-manager'],capture_output=True,timeout=120).returncode==0
 except Exception:
  p.unlink(missing_ok=True);raise
 (checkpoint/'created-file.txt').write_text(str(p)+'\n')
 return {'configuration_valid':True,'positive_rule_test':True,'unrelated_key_rejected':True,'vendor_rules_modified':False,'rule_id':'120560','observed_at':time.time()}
if __name__=='__main__':print(json.dumps(apply()))
