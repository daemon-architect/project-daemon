"""Protected sudo command logging with native rotation and persistent audit watch."""
import pathlib,subprocess,json,time,os,hashlib
os.umask(0o077)
def run(args,timeout=30):return subprocess.run(args,capture_output=True,text=True,timeout=timeout)
def active(u):return run(['systemctl','is-active','--quiet',u]).returncode==0
assert os.geteuid()==0 and active('auditd') and active('wazuh-agent') and active('ssh')
assert active('logrotate.timer') and pathlib.Path('/usr/sbin/logrotate').exists(),'Native rotation prerequisite missing'
assert run(['/usr/sbin/visudo','-c']).returncode==0
assert 'enabled 1' in run(['auditctl','-s']).stdout,'Audit policy immutable; defer'
files={pathlib.Path('/etc/sudoers.d/60-daemon-command-log'):'Defaults logfile="/var/log/sudo.log"\n',
 pathlib.Path('/etc/logrotate.d/daemon-sudo-command-log'):'/var/log/sudo.log {\n daily\n rotate 7\n maxsize 10M\n missingok\n notifempty\n compress\n delaycompress\n create 0600 root root\n}\n',
 pathlib.Path('/etc/audit/rules.d/64-daemon-sudo-log.rules'):'-w /var/log/sudo.log -p wa -k sudo_log_file\n'}
assert all(not p.exists() and not p.is_symlink() for p in files),'Existing managed file requires review'
log=pathlib.Path('/var/log/sudo.log');assert not log.exists() and not log.is_symlink(),'Preserve existing log'
protected=[pathlib.Path(x) for x in ['/etc/sudoers','/etc/passwd','/etc/shadow','/etc/group','/etc/gshadow']]
before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
cp=pathlib.Path('/var/lib/daemon/security-hardening')/('sudo-log-'+str(time.time_ns()));cp.mkdir(parents=True,mode=0o700)
(cp/'protected-before.json').write_text(json.dumps(before));written=[];watch=False
try:
 log.touch(mode=0o600);log.chmod(0o600)
 for p,body in files.items():
  p.write_text(body);p.chmod(0o440 if p.parent.name=='sudoers.d' else 0o640);written.append(p)
 assert run(['/usr/sbin/visudo','-c']).returncode==0,'Sudo syntax rejected'
 assert run(['/usr/sbin/logrotate','--debug','/etc/logrotate.d/daemon-sudo-command-log']).returncode==0,'Rotation syntax rejected'
 assert run(['auditctl','-w',str(log),'-p','wa','-k','sudo_log_file']).returncode==0;watch=True
 r=run(['sudo','-n','/usr/bin/true']);assert r.returncode==0,'Harmless sudo acceptance failed'
 assert 'COMMAND=/usr/bin/true' in log.read_text(),'Command log not delivered'
 assert any('/var/log/sudo.log' in x and '-k sudo_log_file' in x for x in run(['auditctl','-l']).stdout.splitlines())
 assert all(hashlib.sha256(p.read_bytes()).hexdigest()==before[str(p)] for p in protected),'Protected account/policy changed'
 assert all(active(u) for u in ['ssh','auditd','wazuh-agent','logrotate.timer'])
 result={'completed_at':time.time(),'command_logged':True,'file_mode':'0600','rotation_count':7,'native_rotation_active':True,'persistent_audit_watch':True,'protected_identity_files_unchanged':True,'checkpoint':str(cp),'test_command':'sudo -n /usr/bin/true'}
 (cp/'result.json').write_text(json.dumps(result));print(json.dumps(result))
except BaseException:
 if watch:run(['auditctl','-W',str(log),'-p','wa','-k','sudo_log_file'])
 for p in written:
  if p.read_text()==files[p]:p.unlink()
 raise
