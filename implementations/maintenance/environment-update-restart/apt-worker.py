import pathlib,json,subprocess,time,os,shutil,re
root=pathlib.Path('/var/lib/daemon/environment-update-restart-20261102/os-updates')/('apt-'+str(time.time_ns()));root.mkdir(parents=True,mode=0o700);latest=root.parent/'latest.json'
state={'phase':'checking','started_at':time.time(),'checkpoint':str(root)}
def save():
 t=latest.with_suffix('.new');t.write_text(json.dumps(state,indent=2));t.chmod(0o600);t.replace(latest)
def call(args,timeout=1200,name='command'):
 with (root/(name+'.log')).open('w') as f:p=subprocess.run(args,stdout=f,stderr=subprocess.STDOUT,timeout=timeout,env={**os.environ,'DEBIAN_FRONTEND':'noninteractive','NEEDRESTART_MODE':'l'})
 return p.returncode
save()
try:
 (root/'packages-before.txt').write_text(subprocess.check_output(['dpkg-query','-W','-f=${Package} ${Version}\n'],text=True));(root/'packages-before.txt').chmod(0o600)
 before=[l for l in subprocess.check_output(['/usr/sbin/sshd','-T'],text=True).splitlines() if l.startswith(('passwordauthentication ','permitrootlogin ','pubkeyauthentication '))];state['ssh_policy_before']=before
 shutil.copytree('/etc/ssh',root/'ssh',symlinks=True);shutil.copytree('/etc/apt',root/'apt',symlinks=True)
 assert call(['apt-get','update','-o','APT::Update::Error-Mode=any'],name='metadata')==0,'Signed metadata refresh failed'
 p=subprocess.run(['apt-get','-s','--with-new-pkgs','upgrade'],capture_output=True,text=True,timeout=60);assert p.returncode==0;assert not any(l.startswith('Remv ') for l in p.stdout.splitlines()),'Unexpected removals require review'
 state['planned_packages']=[l for l in p.stdout.splitlines() if l.startswith('Inst ')];state['phase']='installing';save()
 if state['planned_packages']:
  assert call(['apt-get','-y','--no-remove','--with-new-pkgs','-o','Dpkg::Options::=--force-confold','upgrade'],name='upgrade')==0,'Native package update failed'
 after=[l for l in subprocess.check_output(['/usr/sbin/sshd','-T'],text=True).splitlines() if l.startswith(('passwordauthentication ','permitrootlogin ','pubkeyauthentication '))]
 if before!=after:
  shutil.copytree(root/'ssh','/etc/ssh',dirs_exist_ok=True,symlinks=True);assert subprocess.run(['/usr/sbin/sshd','-t']).returncode==0;subprocess.run(['systemctl','reload','ssh'],check=True);raise RuntimeError('SSH policy drift restored; review required')
 assert subprocess.run(['/usr/sbin/sshd','-t'],capture_output=True).returncode==0
 p=subprocess.run(['apt-get','-s','--with-new-pkgs','upgrade'],capture_output=True,text=True,timeout=60);state.update(phase='complete',completed_at=time.time(),updated_count=len(state['planned_packages']),remaining_packages=[l for l in p.stdout.splitlines() if l.startswith('Inst ')],ssh_policy_preserved=True,reboot_marker=pathlib.Path('/var/run/reboot-required').exists())
 (root/'packages-after.txt').write_text(subprocess.check_output(['dpkg-query','-W','-f=${Package} ${Version}\n'],text=True));(root/'packages-after.txt').chmod(0o600);save()
except Exception as e:state.update(phase='failed',error=type(e).__name__+': '+str(e));save();raise
