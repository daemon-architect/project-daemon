"""Install only the reviewed audit dependencies; leave authentication unchanged."""
import subprocess,pathlib,json,time,os
packages=['auditd','audispd-plugins']
p=subprocess.run(['apt-get','-s','install',*packages],capture_output=True,text=True,timeout=60)
assert p.returncode==0
install=[s.split()[1] for s in p.stdout.splitlines() if s.startswith('Inst ')]
assert set(install)=={'auditd','audispd-plugins','libauparse0t64'}
assert not any(s.startswith('Remv ') for s in p.stdout.splitlines())
cp=pathlib.Path('/var/lib/daemon/security-hardening')/('audit-install-'+str(time.time_ns()));cp.mkdir(mode=0o700,parents=True)
with (cp/'apt.log').open('w') as log:
 p=subprocess.run(['apt-get','-y','--no-remove','install',*packages],stdout=log,stderr=subprocess.STDOUT,timeout=180,env={**os.environ,'DEBIAN_FRONTEND':'noninteractive','NEEDRESTART_MODE':'l'})
assert p.returncode==0
assert subprocess.run(['systemctl','is-active','--quiet','auditd']).returncode==0
print(json.dumps({'installed_packages':install,'audit_active':True,'checkpoint':str(cp),'reboot_performed':False}))
