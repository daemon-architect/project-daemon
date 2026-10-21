"""Add bounded persistent identity/configuration audit watches, independent of sudo."""
import json,pathlib,subprocess,shutil,time,re,platform

def command(*args):
 return subprocess.check_output(args,text=True,stderr=subprocess.PIPE,timeout=20).strip()

def apply():
 assert shutil.disk_usage('/').free>2*1024**3
 assert shutil.which('auditctl') and shutil.which('augenrules')
 assert command('systemctl','is-active','auditd')=='active'
 status=command('auditctl','-s');assert re.search(r'^enabled\s+1$',status,re.M)
 directory=pathlib.Path('/etc/audit/rules.d');rules=directory/'50-daemon-security.rules'
 assert not rules.exists(),'Review existing managed rules before changing them'
 assert any(line.strip()=='-D' for p in directory.glob('*.rules') for line in p.read_text().splitlines()),'Persistent reload must support exact rollback'
 current=command('auditctl','-l')
 assert current=='No rules','Review existing live rules before additive deployment'
 paths={'/etc/passwd':'identity','/etc/group':'identity','/etc/shadow':'identity','/etc/gshadow':'identity','/etc/security/opasswd':'identity','/etc/hosts':'system-locale','/etc/hostname':'system-locale','/etc/network':'system-locale','/etc/localtime':'time-change','/etc/ssh/sshd_config':'ssh-config','/etc/ssh/sshd_config.d':'ssh-config','/etc/audit':'audit-config'}
 lines=['-w '+p+' -p wa -k '+k for p,k in paths.items() if pathlib.Path(p).exists()]
 assert lines
 checkpoint=pathlib.Path('/var/lib/daemon/security-hardening')/('metadata-'+str(time.time_ns()));checkpoint.mkdir(parents=True,mode=0o700)
 (checkpoint/'live-rules-before.txt').write_text(current+'\n');(checkpoint/'audit-status-before.txt').write_text(status+'\n')
 try:
  rules.write_text('# Bounded identity and security configuration watches. No authentication changes.\n'+'\n'.join(lines)+'\n');rules.chmod(0o600)
  command('augenrules','--load')
  loaded=command('auditctl','-l')
  for line in lines:
   path=line.split()[1];assert re.search(r'(?:-w\s+|path=|dir=)'+re.escape(path)+r'(?:\s|$)',loaded),'Expected watch not loaded'
  after=command('auditctl','-s')
  assert re.search(r'^enabled\s+1$',after,re.M)
  assert int(re.search(r'^lost\s+(\d+)',after,re.M)[1])==int(re.search(r'^lost\s+(\d+)',status,re.M)[1]),'Audit events lost during deployment'
 except Exception:
  rules.unlink(missing_ok=True);command('augenrules','--load');raise
 return {'audit_active':True,'persistent_watches':len(lines),'audit_events_lost_during_deployment':0,'authentication_changed':False,'sudo_required':False,'checkpoint':str(checkpoint),'observed_at':time.time()}
if __name__=='__main__':print(json.dumps(apply()))
