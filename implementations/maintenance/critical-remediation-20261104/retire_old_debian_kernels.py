"""Retire only two obsolete Debian guest kernels; retain active and fallback."""
import json,os,pathlib,subprocess,time
CURRENT='6.12.115+deb13.1-amd64'
FALLBACK='6.12.113+deb13-amd64'
OLD=['linux-image-6.12.107+deb13-amd64','linux-image-6.12.111+deb13-amd64']
def run(a,t=30):return subprocess.run(a,capture_output=True,text=True,timeout=t)
def main():
 assert os.geteuid()==0 and os.uname().release==CURRENT,'Unexpected host/kernel'
 for version in [CURRENT,FALLBACK]:
  for f in ['vmlinuz-'+version,'initrd.img-'+version]:
   p=pathlib.Path('/boot')/f;assert p.is_file() and p.stat().st_size>1024*1024,'Protected boot artifact missing'
  assert (pathlib.Path('/lib/modules')/version/'modules.dep').exists()
 import apt
 cache=apt.Cache();names=[n for n in OLD if n in cache and cache[n].is_installed]
 assert len(names)==2,'This incident helper requires the exact old pair'
 q=run(['apt-get','--simulate','remove',*names],60);assert q.returncode==0
 changes={x.split()[1] for x in q.stdout.splitlines() if x.startswith('Remv ')}
 assert changes==set(names) and not any(x.startswith('Inst ') for x in q.stdout.splitlines()),'Unexpected transaction'
 boot=pathlib.Path('/proc/sys/kernel/random/boot_id').read_text();ssh=run(['/usr/sbin/sshd','-T']).stdout
 root=pathlib.Path('/var/lib/daemon/security-hardening')/('old-kernels-'+str(time.time_ns()));root.mkdir(parents=True,mode=0o700)
 (root/'plan.txt').write_text(q.stdout)
 with (root/'removal.log').open('w') as log:q=subprocess.run(['apt-get','-y','remove',*names],stdout=log,stderr=subprocess.STDOUT,timeout=180,env={**os.environ,'DEBIAN_FRONTEND':'noninteractive','NEEDRESTART_MODE':'l'})
 assert q.returncode==0 and not run(['dpkg','--audit']).stdout.strip()
 cache=apt.Cache();assert not any(cache[n].is_installed for n in names)
 for version in [CURRENT,FALLBACK]:
  assert (pathlib.Path('/boot')/('vmlinuz-'+version)).is_file() and (pathlib.Path('/boot')/('initrd.img-'+version)).is_file()
 assert CURRENT in pathlib.Path('/boot/grub/grub.cfg').read_text() and FALLBACK in pathlib.Path('/boot/grub/grub.cfg').read_text()
 assert pathlib.Path('/proc/sys/kernel/random/boot_id').read_text()==boot and os.uname().release==CURRENT
 assert run(['/usr/sbin/sshd','-t']).returncode==0 and run(['/usr/sbin/sshd','-T']).stdout==ssh
 r={'state':'verified','observed_at':time.time(),'removed':names,'running_kernel':CURRENT,'retained_fallback':FALLBACK,'reboot_performed':False,'ssh_policy_unchanged':True};(root/'receipt.json').write_text(json.dumps(r,indent=2));print(json.dumps(r))
if __name__=='__main__':
 os.umask(0o077);main()
