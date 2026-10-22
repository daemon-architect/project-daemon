"""Upgrade only installed DNS tools/libraries from reviewed configured repositories."""
import subprocess,json,pathlib,time,os
minimum='1:9.20.30-1~deb13u1'
names=[];before={}
for name in ['bind9-dnsutils','bind9-host','bind9-libs']:
 p=subprocess.run(['dpkg-query','-W','-f=${db:Status-Status} ${Version}',name],capture_output=True,text=True)
 if p.returncode==0 and p.stdout.startswith('installed '):names.append(name);before[name]=p.stdout.split()[1]
assert names
assert subprocess.run(['systemctl','is-active','--quiet','named']).returncode!=0,'DNS server dependency requires separate review'
p=subprocess.run(['apt-get','-s','--only-upgrade','install',*names],capture_output=True,text=True,timeout=60)
assert p.returncode==0
planned=[line.split()[1] for line in p.stdout.splitlines() if line.startswith('Inst ')]
assert set(planned)==set(names)
assert not any(line.startswith('Remv ') for line in p.stdout.splitlines())
cp=pathlib.Path('/var/lib/daemon/security-hardening')/('dns-library-fix-'+str(time.time_ns()));cp.mkdir(parents=True,mode=0o700)
(cp/'versions-before.json').write_text(json.dumps(before))
with (cp/'apt.log').open('w') as log:
 p=subprocess.run(['apt-get','-y','--no-remove','--only-upgrade','install',*names],stdout=log,stderr=subprocess.STDOUT,timeout=180,env={**os.environ,'DEBIAN_FRONTEND':'noninteractive','NEEDRESTART_MODE':'l'})
assert p.returncode==0
after={n:subprocess.check_output(['dpkg-query','-W','-f=${Version}',n],text=True).strip() for n in names}
assert all(subprocess.run(['dpkg','--compare-versions',v,'ge',minimum]).returncode==0 for v in after.values())
assert subprocess.run(['systemctl','is-active','--quiet','ssh']).returncode==0
r={'before':before,'after':after,'ssh_active':True,'reboot_performed':False,'checkpoint':str(cp)};(cp/'receipt.json').write_text(json.dumps(r,indent=2));print(json.dumps(r))
