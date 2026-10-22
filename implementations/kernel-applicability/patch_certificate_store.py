import subprocess,json,pathlib,os,time
old=subprocess.check_output(['dpkg-query','-W','-f=${Version}','ca-certificates'],text=True).strip();p=subprocess.run(['apt-get','-s','install','--only-upgrade','ca-certificates'],capture_output=True,text=True,timeout=60);assert p.returncode==0
inst=[s.split()[1] for s in p.stdout.splitlines() if s.startswith('Inst ')];assert inst==['ca-certificates'];assert not any(s.startswith('Remv ') for s in p.stdout.splitlines())
root=pathlib.Path('/var/lib/daemon/security-hardening')/('ca-store-update-'+str(time.time_ns()));root.mkdir(parents=True,mode=0o700)
with (root/'apt.log').open('w') as f:p=subprocess.run(['apt-get','-y','--no-remove','install','--only-upgrade','ca-certificates'],stdout=f,stderr=subprocess.STDOUT,timeout=180,env={**os.environ,'DEBIAN_FRONTEND':'noninteractive','NEEDRESTART_MODE':'l'})
assert p.returncode==0
new=subprocess.check_output(['dpkg-query','-W','-f=${Version}','ca-certificates'],text=True).strip();assert subprocess.run(['dpkg','--compare-versions',new,'ge','20250419+deb13u1']).returncode==0
print(json.dumps({'package':'ca-certificates','before':old,'after':new,'reboot_performed':False,'ssh_active':subprocess.run(['systemctl','is-active','--quiet','ssh']).returncode==0}))
