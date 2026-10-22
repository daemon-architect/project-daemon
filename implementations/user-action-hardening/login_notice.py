"""Install non-disclosing login notices without changing SSH authentication."""
import pathlib,subprocess,json,time,shutil,os
NOTICE='Authorized access only. Activity may be monitored and recorded. Disconnect if you are not authorized.\n'
def apply():
 def run(*args):return subprocess.check_output(args,text=True,stderr=subprocess.PIPE).strip()
 def effective():return dict(x.split(' ',1) for x in run('/usr/sbin/sshd','-T').splitlines())
 before=effective();assert before.get('banner')=='none','Existing banner requires review'
 main=pathlib.Path('/etc/ssh/sshd_config').read_text();assert any(l.strip().startswith('Include /etc/ssh/sshd_config.d/') for l in main.splitlines())
 drop=pathlib.Path('/etc/ssh/sshd_config.d/00-daemon-login-notice.conf');assert not drop.exists()
 paths=[pathlib.Path('/etc/issue'),pathlib.Path('/etc/issue.net')];assert all(p.is_file() and not p.is_symlink() for p in paths)
 cp=pathlib.Path('/var/lib/daemon/security-hardening')/('login-notice-'+str(time.time_ns()));cp.mkdir(parents=True,mode=0o700)
 for p in paths:shutil.copy2(p,cp/p.name)
 try:
  for p in paths:p.write_text(NOTICE);p.chmod(0o644)
  drop.write_text('Banner /etc/issue.net\n');drop.chmod(0o644)
  run('/usr/sbin/sshd','-t');after=effective();assert after['banner']=='/etc/issue.net'
  assert {k:v for k,v in before.items() if k!='banner'}=={k:v for k,v in after.items() if k!='banner'},'Unexpected SSH setting changed'
  run('systemctl','reload','ssh');assert run('systemctl','is-active','ssh')=='active'
 except Exception:
  drop.unlink(missing_ok=True)
  for p in paths:shutil.copy2(cp/p.name,p)
  subprocess.run(['systemctl','reload','ssh'],capture_output=True);raise
 result={'observed_at':time.time(),'notice_installed':True,'authentication_unchanged':True,'ssh_active':True,'checkpoint':str(cp)};(cp/'receipt.json').write_text(json.dumps(result,indent=2));return result
if __name__=='__main__':print(json.dumps(apply()))
