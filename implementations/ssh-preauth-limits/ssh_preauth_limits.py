"""Bound unauthenticated SSH resource use; retain all authentication settings."""
import json,pathlib,subprocess,time

def apply():
 def run(*args):return subprocess.check_output(args,text=True,stderr=subprocess.PIPE).strip()
 def effective():return dict(x.split(' ',1) for x in run('/usr/sbin/sshd','-T').splitlines())
 before=effective()
 assert before['maxstartups']=='10:30:100' and before['logingracetime']=='120','Unexpected existing limits; review required'
 target=pathlib.Path('/etc/ssh/sshd_config.d/00-daemon-preauth-limits.conf')
 assert not target.exists(),'Managed file already exists'
 assert any(x.strip().startswith('Include /etc/ssh/sshd_config.d/') for x in pathlib.Path('/etc/ssh/sshd_config').read_text().splitlines())
 checkpoint=pathlib.Path('/var/lib/daemon/security-hardening')/('ssh-preauth-'+str(time.time_ns()))
 checkpoint.mkdir(parents=True,mode=0o700)
 (checkpoint/'effective-before.json').write_text(json.dumps(before,indent=2))
 try:
  target.write_text('# Limit unauthenticated connection resource consumption.\nMaxStartups 10:30:60\nLoginGraceTime 60\n');target.chmod(0o644)
  run('/usr/sbin/sshd','-t');after=effective()
  delta={k:after.get(k) for k in set(before)|set(after) if before.get(k)!=after.get(k)}
  assert delta=={'maxstartups':'10:30:60','logingracetime':'60'},'Unexpected effective setting change'
  run('systemctl','reload','ssh')
  for attempt in range(20):
   state=run('systemctl','show','ssh','--property=ActiveState','--value')
   if state=='active':break
   time.sleep(0.25)
  assert state=='active','SSH did not settle to active after reload'
 except Exception:
  target.unlink(missing_ok=True);subprocess.run(['systemctl','reload','ssh'],capture_output=True);raise
 result={'observed_at':time.time(),'changed':delta,'all_other_effective_settings_preserved':True,'ssh_active':True,'checkpoint':str(checkpoint)}
 (checkpoint/'receipt.json').write_text(json.dumps(result,indent=2));return result
if __name__=='__main__':print(json.dumps(apply()))
