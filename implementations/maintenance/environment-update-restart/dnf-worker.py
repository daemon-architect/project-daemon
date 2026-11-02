import pathlib,json,subprocess,time,os,shutil
root=pathlib.Path('/var/lib/daemon/environment-update-restart-20261102/os-updates')/('dnf-'+str(time.time_ns()));root.mkdir(parents=True,mode=0o700);latest=root.parent/'latest.json';state={'phase':'checking','started_at':time.time(),'checkpoint':str(root),'application_packages_excluded':['wazuh*','plexmediaserver']}
def save():
 t=latest.with_suffix('.new');t.write_text(json.dumps(state,indent=2));t.chmod(0o600);t.replace(latest)
save()
try:
 before=[l for l in subprocess.check_output(['/usr/sbin/sshd','-T'],text=True).splitlines() if l.startswith(('passwordauthentication ','permitrootlogin ','pubkeyauthentication '))];shutil.copytree('/etc/ssh',root/'ssh',symlinks=True)
 shutil.copytree('/etc/yum.repos.d',root/'repos',symlinks=True);(root/'packages-before.txt').write_text(subprocess.check_output(['rpm','-qa','--qf','%{NAME} %{VERSION}-%{RELEASE}\n'],text=True))
 state['phase']='installing';save()
 with (root/'update.log').open('w') as f:p=subprocess.run(['dnf','-y','--refresh','--setopt=gpgcheck=1','--setopt=sslverify=1','--setopt=keepcache=1','upgrade','--exclude=wazuh*','--exclude=plexmediaserver'],stdout=f,stderr=subprocess.STDOUT,timeout=1800)
 assert p.returncode==0,'Signed distribution update failed'
 after=[l for l in subprocess.check_output(['/usr/sbin/sshd','-T'],text=True).splitlines() if l.startswith(('passwordauthentication ','permitrootlogin ','pubkeyauthentication '))]
 if before!=after:
  shutil.copytree(root/'ssh','/etc/ssh',dirs_exist_ok=True,symlinks=True);assert subprocess.run(['/usr/sbin/sshd','-t']).returncode==0;subprocess.run(['systemctl','reload','sshd'],check=True);raise RuntimeError('SSH policy drift restored; review required')
 assert subprocess.run(['/usr/sbin/sshd','-t'],capture_output=True).returncode==0
 post=subprocess.check_output(['rpm','-qa','--qf','%{NAME} %{VERSION}-%{RELEASE}\n'],text=True);(root/'packages-after.txt').write_text(post);old=dict(l.split(' ',1) for l in (root/'packages-before.txt').read_text().splitlines());new=dict(l.split(' ',1) for l in post.splitlines());changes=[{'package':n,'before':old.get(n),'after':v} for n,v in new.items() if old.get(n)!=v]
 state.update(phase='complete',completed_at=time.time(),ssh_policy_preserved=True,changed_packages=changes,running_kernel=subprocess.check_output(['uname','-r'],text=True).strip());save()
except Exception as e:state.update(phase='failed',error=type(e).__name__+': '+str(e));save();raise
