"""Remove only the reviewed unused MON development toolchain; retain runtimes."""
import fcntl,hashlib,json,os,pathlib,subprocess,time
NAMES={'golang','golang-doc','golang-go','golang-src','golang-1.24','golang-1.24-go','golang-1.24-src'}

def run(a,t=35):return subprocess.run(a,capture_output=True,text=True,timeout=t)
def main():
 assert os.geteuid()==0
 import apt
 cache=apt.Cache();assert all(cache[n].is_installed for n in NAMES)
 assert not NAMES.intersection(run(['apt-mark','showhold']).stdout.split())
 p=run(['apt-get','--simulate','remove',*sorted(NAMES)]);assert p.returncode==0
 removals={x.split()[1].split(':')[0] for x in p.stdout.splitlines() if x.startswith('Remv ')}
 assert removals==NAMES and not any(x.startswith('Inst ') for x in p.stdout.splitlines()),'Unexpected removal plan'
 required=['prometheus','grafana-server','alertmanager','rsyslog','auditd','wazuh-agent','elastic-agent','ssh']
 before={u:run(['systemctl','show',u,'-p','MainPID','--value']).stdout.strip() for u in required}
 assert all(run(['systemctl','is-active','--quiet',u]).returncode==0 for u in required)
 assert not run(['dpkg','--audit']).stdout.strip()
 needles=['/usr/bin/go','/usr/lib/go-1.24',"'go'",'"go"','go build','go install','go version','go test','go tool','go run']
 for root in ['/usr/local/sbin','/usr/local/libexec','/etc/systemd/system','/opt/daemon']:
  for q in pathlib.Path(root).rglob('*'):
   if not q.is_file() or q.is_symlink() or q.suffix not in ['.py','.sh','.service','.timer',''] or q.stat().st_size>512*1024 or any(x in q.parts for x in ['node_modules','.git','secrets','cache']):continue
   try:text=q.read_text()
   except (OSError,UnicodeError):continue
   assert not any(n in text for n in needles),'A configured consumer requires review'
 root=pathlib.Path('/var/lib/daemon/security-hardening')/('unused-go-'+str(time.time_ns()));root.mkdir(parents=True,mode=0o700)
 (root/'packages-before.json').write_text(json.dumps({n:cache[n].installed.version for n in sorted(NAMES)}));(root/'plan.txt').write_text(p.stdout)
 with (root/'removal.log').open('w') as log:p=subprocess.run(['apt-get','-y','remove',*sorted(NAMES)],stdout=log,stderr=subprocess.STDOUT,timeout=180,env={**os.environ,'DEBIAN_FRONTEND':'noninteractive','NEEDRESTART_MODE':'l'})
 assert p.returncode==0 and not run(['dpkg','--audit']).stdout.strip()
 cache=apt.Cache();assert not any(cache[n].is_installed for n in NAMES)
 assert all(run(['systemctl','is-active','--quiet',u]).returncode==0 and run(['systemctl','show',u,'-p','MainPID','--value']).stdout.strip()==before[u] for u in required)
 result={'state':'verified','observed_at':time.time(),'removed_packages':sorted(NAMES),'configured_consumers':0,'runtime_pids_unchanged':True,'services_active':True,'reboot_performed':False,'recovery':'Recent whole-guest backup retained; exact former package versions preserved locally. No old compiler reinstallation was executed.'};(root/'receipt.json').write_text(json.dumps(result,indent=2));return result
if __name__=='__main__':
 os.umask(0o077)
 with open('/run/daemon-critical-updates.lock','a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);print(json.dumps(main()))
