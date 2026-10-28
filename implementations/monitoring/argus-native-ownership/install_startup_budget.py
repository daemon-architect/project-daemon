#!/usr/bin/python3
"""Upgrade only the recorded owned retry policy without restarting healthy Salt."""
import pathlib,os,subprocess,time,tempfile
B=pathlib.Path(__file__).resolve().parent;p=pathlib.Path('/etc/systemd/system/salt-master.service.d/80-daemon-boot-retry.conf');new=(B/'units/salt-master.service.d/80-daemon-boot-retry.conf').read_text()
def normal(s):return '\n'.join(l.strip() for l in s.splitlines() if l.strip() and not l.lstrip().startswith('#'))
assert os.geteuid()==0 and p.is_file()
old=p.read_text();prior=new.replace('StartLimitIntervalSec=1800','StartLimitIntervalSec=900').replace('TimeoutStartSec=300\n','')
if normal(old)==normal(new):print('Recorded startup budget already installed');raise SystemExit(0)
assert normal(old)==normal(prior),'Unexpected retry policy requires review'
cp=pathlib.Path('/var/backups/daemon')/('salt-startup-budget-'+str(time.time_ns()));cp.mkdir(mode=0o700,parents=True);(cp/'prior.conf').write_text(old);(cp/'prior.conf').chmod(0o600)
def pid():return subprocess.check_output(['systemctl','show','salt-master','-p','MainPID','--value'],text=True).strip()
before=pid();fd,n=tempfile.mkstemp(dir=p.parent)
with os.fdopen(fd,'w') as f:os.fchmod(f.fileno(),0o644);f.write(new);f.flush();os.fsync(f.fileno())
os.replace(n,p)
try:
 subprocess.run(['systemctl','daemon-reload'],check=True);assert pid()==before,'Native control lifecycle unexpectedly changed'
except Exception:p.write_text(old);subprocess.run(['systemctl','daemon-reload']);raise
print('Recorded five-minute startup budget installed; native control was not restarted')
