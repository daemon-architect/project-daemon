"""Add missing bounded audit watches; preserve existing rules and authentication."""
import pathlib,subprocess,json,re,time,os
WATCHES={'/etc/nsswitch.conf':'identity','/etc/pam.conf':'identity','/etc/pam.d':'identity','/etc/networks':'system-locale','/etc/apparmor':'MAC-policy','/etc/apparmor.d':'MAC-policy'}

def run():
 os.umask(0o077)
 def cmd(*a):return subprocess.check_output(a,text=True,stderr=subprocess.PIPE)
 status=cmd('auditctl','-s');assert re.search(r'^enabled\s+1$',status,re.M),'Audit disabled or immutable; review required'
 assert cmd('systemctl','is-active','auditd').strip()=='active'
 before=cmd('auditctl','-l');target=pathlib.Path('/etc/audit/rules.d/63-daemon-identity-policy.rules');assert not target.exists(),'Review existing managed policy before editing'
 selected={p:k for p,k in WATCHES.items() if pathlib.Path(p).exists() and not pathlib.Path(p).is_symlink() and not re.search(r'(?:-w\s+|path=|dir=)'+re.escape(p)+r'(?:\s|$)',before)}
 cp=pathlib.Path('/var/lib/daemon/security-hardening')/('identity-policy-'+str(time.time_ns()));cp.mkdir(parents=True,mode=0o700);(cp/'audit-status-before.txt').write_text(status);(cp/'audit-rules-before.txt').write_text(before)
 lines=['# Bounded metadata writes and attributes; no file contents or blanket syscall capture.']+['-w '+p+' -p wa -k '+k for p,k in selected.items()]
 try:
  target.write_text('\n'.join(lines)+'\n');target.chmod(0o600)
  subprocess.run(['augenrules','--load'],capture_output=True,check=True,timeout=30)
  after=cmd('auditctl','-l')
  assert all(re.search(r'(?:-w\s+|path=|dir=)'+re.escape(p)+r'(?:\s|$)',after) for p in WATCHES if pathlib.Path(p).exists() and not pathlib.Path(p).is_symlink())
  assert cmd('systemctl','is-active','auditd').strip()=='active'
 except Exception:
  target.unlink(missing_ok=True);subprocess.run(['augenrules','--load'],capture_output=True,timeout=30);raise
 r={'added_watches':len(selected),'watched_paths':list(selected),'all_existing_target_paths_covered':True,'audit_active':True,'authentication_changed':False,'network_configuration_changed':False,'checkpoint':str(cp),'observed_at':time.time()};(cp/'receipt.json').write_text(json.dumps(r,indent=2));return r
if __name__=='__main__':print(json.dumps(run()))
