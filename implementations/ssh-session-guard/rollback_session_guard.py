"""Restore the saved SSH drop-in and directory modes; run as root on the changed host."""
import json,pathlib,subprocess,sys,os
assert os.geteuid()==0,'ROOT_REQUIRED'
assert len(sys.argv)==2,'Pass the exact checkpoint path printed by deployment'
cp=pathlib.Path(sys.argv[1]).resolve();assert cp.parent==pathlib.Path('/var/lib/daemon/security-hardening') and cp.name.startswith('ssh-session-'),'CHECKPOINT_SCOPE'
assert (cp/'before-effective.json').is_file() and (cp/'cron-metadata.json').is_file(),'CHECKPOINT_INCOMPLETE'
p=pathlib.Path('/etc/ssh/sshd_config.d/00-daemon-connection-health.conf');prior=cp/'prior-dropin'
if prior.exists():p.write_bytes(prior.read_bytes());p.chmod(0o644)
else:p.unlink(missing_ok=True)
for x in json.loads((cp/'cron-metadata.json').read_text()):
 assert x['path'] in ['/etc/cron.daily','/etc/cron.weekly','/etc/cron.d'] and x['uid']==0 and x['gid']==0,'METADATA_SCOPE'
 pathlib.Path(x['path']).chmod(x['mode'])
assert subprocess.run(['/usr/sbin/sshd','-t'],capture_output=True).returncode==0,'SSH_INVALID_STOP'
assert subprocess.run(['systemctl','reload','ssh'],capture_output=True).returncode==0,'SSH_RELOAD_FAILED'
print(json.dumps({'rollback_complete':True,'service_active':subprocess.run(['systemctl','is-active','--quiet','ssh']).returncode==0}))
