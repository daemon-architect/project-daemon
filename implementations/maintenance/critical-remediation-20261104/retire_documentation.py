"""Retire one orphaned Go documentation package; no runtime removal."""
import os,json,pathlib,subprocess,time,hashlib
NAME='golang-1.24-doc'
def cmd(a,t=35):return subprocess.run(a,capture_output=True,text=True,timeout=t)
assert os.geteuid()==0
assert cmd(['dpkg-query','-W','-f=${db:Status-Abbrev}',NAME]).stdout=='ii '
assert NAME not in cmd(['apt-mark','showhold']).stdout.split()
files=cmd(['dpkg-query','-L',NAME]).stdout.splitlines()
regular=[pathlib.Path(p) for p in files if pathlib.Path(p).is_file() and not pathlib.Path(p).is_symlink()]
assert regular and all(str(p).startswith('/usr/share/doc/'+NAME+'/') and not p.stat().st_mode&0o111 for p in regular),'Executable/runtime payload requires separate review'
units=['ssh','prometheus','grafana-server','alertmanager','rsyslog','auditd','wazuh-agent','elastic-agent']
before={u:cmd(['systemctl','show',u,'-p','MainPID','--value']).stdout for u in units}
assert all(cmd(['systemctl','is-active','--quiet',u]).returncode==0 for u in units)
boot=pathlib.Path('/proc/sys/kernel/random/boot_id').read_text();ssh=cmd(['/usr/sbin/sshd','-T']).stdout
permit=pathlib.Path('/usr/local/sbin/daemon-update-permit')
if permit.exists():assert cmd([str(permit)]).returncode==0
q=cmd(['apt-get','--simulate','remove',NAME]);assert q.returncode==0
assert {x.split()[1] for x in q.stdout.splitlines() if x.startswith('Remv ')}=={NAME} and not any(x.startswith('Inst ') for x in q.stdout.splitlines())
root=pathlib.Path('/var/lib/daemon/security-hardening')/('orphan-doc-'+str(time.time_ns()));root.mkdir(parents=True,mode=0o700);(root/'plan.txt').write_text(q.stdout)
with (root/'removal.log').open('w') as log:r=subprocess.run(['apt-get','-y','remove',NAME],stdout=log,stderr=subprocess.STDOUT,timeout=120,env={**os.environ,'DEBIAN_FRONTEND':'noninteractive','NEEDRESTART_MODE':'l'})
assert r.returncode==0 and not cmd(['dpkg','--audit']).stdout.strip()
assert cmd(['dpkg-query','-W','-f=${db:Status-Abbrev}',NAME]).stdout!='ii '
assert all(cmd(['systemctl','is-active','--quiet',u]).returncode==0 and cmd(['systemctl','show',u,'-p','MainPID','--value']).stdout==before[u] for u in units)
assert pathlib.Path('/proc/sys/kernel/random/boot_id').read_text()==boot and cmd(['/usr/sbin/sshd','-T']).stdout==ssh
out={'state':'verified','observed_at':time.time(),'removed_packages':[NAME],'documentation_only':True,'runtime_executables_removed':0,'required_services_and_pids_unchanged':True,'ssh_policy_unchanged':True,'reboot_performed':False,'not_a_runtime_vulnerability_fix':True};(root/'receipt.json').write_text(json.dumps(out,indent=2));print(json.dumps(out))
