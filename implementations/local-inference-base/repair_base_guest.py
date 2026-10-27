#!/usr/bin/env python3
"""One-guest bootstrap repair. Run inside the approved new guest; no model/application downloads."""
import json,pathlib,subprocess,time,os,pwd,grp,socket
ROOT=pathlib.Path('/var/lib/daemon/local-llm')
def command(args,timeout=45):
 p=subprocess.run(args,capture_output=True,text=True,timeout=timeout,env={**os.environ,'DEBIAN_FRONTEND':'noninteractive'})
 if p.returncode:raise RuntimeError('Command failed: '+args[0])
 return p.stdout
def readiness():
 units=['qemu-guest-agent','docker','ssh']
 return all(subprocess.run(['systemctl','is-active','--quiet',n],capture_output=True,timeout=10).returncode==0 for n in units)
def save(stage,**extra):
 p=ROOT/'base-repair-current.json';tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps({'state':stage,'observed_at':time.time(),**extra}));tmp.chmod(0o600);tmp.replace(p)
def main():
 os.umask(0o077);assert pathlib.Path('/etc/hostname').read_text().strip()=='daemon-llm-01';assert os.geteuid()==0
 policy=json.loads((ROOT/'base-repair-policy.json').read_text());pub=policy['operator_public_key'];assert pub.startswith('ssh-ed25519 ') and '\n' not in pub
 marker=ROOT/'base-ready'
 if readiness() and marker.exists():save('already_ready');return
 marker.unlink(missing_ok=True);save('preflight')
 try:account=pwd.getpwnam('operator')
 except KeyError:
  grp.getgrnam('users');grp.getgrnam('sudo')
  command(['useradd','--create-home','--gid','users','--groups','sudo','--shell','/bin/bash','operator'])
  account=pwd.getpwnam('operator')
 assert account.pw_uid>=1000 and account.pw_dir=='/home/operator' and account.pw_shell=='/bin/bash'
 home=pathlib.Path(account.pw_dir);ssh=home/'.ssh';assert not ssh.is_symlink();ssh.mkdir(mode=0o700,exist_ok=True);ssh.chmod(0o700);os.chown(ssh,account.pw_uid,account.pw_gid)
 keys=ssh/'authorized_keys';assert not keys.is_symlink();existing=keys.read_text() if keys.exists() else ''
 if pub not in existing.splitlines():keys.write_text(existing.rstrip()+'\n'+pub+'\n')
 keys.chmod(0o600);os.chown(keys,account.pw_uid,account.pw_gid)
 sudo=pathlib.Path('/etc/sudoers.d/91-daemon-operator');text='operator ALL=(ALL) NOPASSWD:ALL\n'
 assert not sudo.exists() or sudo.read_text()==text
 sudo.write_text(text);sudo.chmod(0o440);command(['visudo','-cf',str(sudo)])
 save('management_account_ready')
 socket.getaddrinfo('archive.ubuntu.com',443,type=socket.SOCK_STREAM)
 # Existing OS trust roots and signed Ubuntu repositories remain authoritative.
 command(['apt-get','-o','Acquire::Retries=2','-o','Acquire::http::Timeout=20','-o','APT::Update::Error-Mode=any','update'],180)
 command(['apt-get','-y','--no-install-recommends','-o','Acquire::Retries=2','install','qemu-guest-agent','docker.io','nginx','curl','zstd','python3','nftables'],600)
 save('packages_installed')
 command(['systemctl','enable','--now','qemu-guest-agent','docker','ssh'])
 command(['systemctl','disable','--now','nginx'])
 assert readiness(),'Base service checks failed'
 command(['/usr/sbin/sshd','-t'])
 effective=command(['/usr/sbin/sshd','-T']);assert 'passwordauthentication no' in effective and 'kbdinteractiveauthentication no' in effective,'Unexpected SSH authentication policy'
 status=command(['passwd','--status','operator']).split();assert len(status)>1 and status[1]=='L','Expected existing key-only account policy'
 marker.touch(mode=0o600);save('base_repaired',ready=True,password_authentication_enabled=False,model_downloads_started=False)
 command(['systemctl','disable','daemon-llm-base-repair.service'])
if __name__=='__main__':
 try:main()
 except Exception as e:
  (ROOT/'base-ready').unlink(missing_ok=True);save('failed',error_type=type(e).__name__);raise
