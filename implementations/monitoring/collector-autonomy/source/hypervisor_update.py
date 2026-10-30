#!/usr/bin/python3
"""Fixed scheduled hypervisor update action; no caller-selected shell or packages."""
import apt,fcntl,json,os,pathlib,re,shutil,socket,subprocess,sys,time
sys.path.insert(0,'/usr/local/lib/daemon')
from hypervisor_health_policy import validate_cluster
ROOT=pathlib.Path('/var/lib/daemon/hypervisor-updates')
SERVICES=['pveproxy', 'pvedaemon', 'pve-cluster', 'corosync', 'wazuh-agent', 'elastic-agent', 'rsyslog']
def trusted(version):
 return any(o.trusted and ((o.origin=='Debian' and o.codename in ['trixie','trixie-updates','trixie-security']) or (o.origin=='Proxmox' and o.codename=='trixie' and o.component in ['pve-no-subscription','no-subscription'])) for o in version.origins)
def command(args,timeout=60):return subprocess.check_output(args,text=True,stderr=subprocess.PIPE,timeout=timeout).strip()
def health(name,cfg):
 cluster=json.loads(command(['pvesh','get','/cluster/status','--output-format','json']))
 validate_cluster(cluster,cfg.get('expected_nodes'),name)
 assert all(subprocess.run(['systemctl','is-active','--quiet',u]).returncode==0 for u in SERVICES),'Required service unhealthy'
 assert not json.loads(command(['pvesh','get','/nodes/'+name+'/tasks','--source','active','--output-format','json'])),'Active Proxmox task; defer'
 assert not command(['dpkg','--audit']),'Package database needs repair'
 subprocess.run(['sshd','-t'],check=True,capture_output=True)
def guests(name):
 return {str(x['vmid']):x['status'] for x in json.loads(command(['pvesh','get','/cluster/resources','--type','vm','--output-format','json'])) if x['node']==name}
def main():
 assert not os.environ.get('SSH_ORIGINAL_COMMAND',''),'No command arguments accepted'
 v=json.load(sys.stdin)
 if v=={'action':'observe'}:
  import runpy
  print(json.dumps(runpy.run_path('/usr/local/lib/daemon/hypervisor-observe.py')['observe']()));return
 assert set(v)=={'action','backup_observed_at','replica_verified'} and v['action']=='update';assert v['replica_verified'] is True
 assert 0<=time.time()-float(v['backup_observed_at'])<3600,'Fresh verified configuration backup required'
 cfg=json.loads(pathlib.Path('/etc/daemon/hypervisor-updates.json').read_text());name=socket.gethostname();assert cfg['hostname']==name and cfg['machine_id']==pathlib.Path('/etc/machine-id').read_text().strip()
 ROOT.mkdir(parents=True,exist_ok=True,mode=0o700);pathlib.Path('/var/lib/daemon/scheduled-updates').mkdir(parents=True,exist_ok=True)
 with open('/var/lib/daemon/scheduled-updates/.lock','a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  r={'host':name,'started_at':time.time(),'phase':'preflight','reboot_performed':False,'packages':[]};cp=ROOT/str(time.time_ns());cp.mkdir(mode=0o700)
  def save():
   p=ROOT/'current.tmp';p.write_text(json.dumps(r,indent=2));p.chmod(0o600);p.replace(ROOT/'current.json')
  def run(args,label,timeout=1800):
   with (cp/(label+'.log')).open('w') as out:
    q=subprocess.run(args,stdout=out,stderr=subprocess.STDOUT,timeout=timeout,env={**os.environ,'DEBIAN_FRONTEND':'noninteractive','NEEDRESTART_MODE':'l'})
   assert q.returncode==0,label+' failed; inspect protected log'
  try:
   assert not pathlib.Path('/etc/daemon/hypervisor-updates.pause').exists(),'Maintenance hold'
   release=dict(line.split('=',1) for line in pathlib.Path('/etc/os-release').read_text().splitlines() if '=' in line);assert release.get('VERSION_ID','').strip(chr(34))=='13','OS major version requires separate plan'
   assert shutil.disk_usage('/').free>4*1024**3,'Insufficient root headroom'
   health(name,cfg);before=guests(name);ssh=command(['sshd','-T']);(cp/'packages-before.txt').write_text(command(['dpkg-query','-W']));shutil.copytree('/etc/apt',cp/'apt',symlinks=True);shutil.copytree('/etc/ssh',cp/'ssh',symlinks=True)
   run(['apt-get','update','-o','APT::Update::Error-Mode=any'],'metadata',180)
   cache=apt.Cache();manager=cache['pve-manager'];assert manager.candidate.version.split('.')[0]==manager.installed.version.split('.')[0]=='9','Major upgrade requires separate plan'
   held=set(command(['apt-mark','showhold']).split());selected=[]
   for p in cache:
    if p.is_installed and p.is_upgradable and p.name not in held:
     assert trusted(p.candidate),'Unapproved package origin: '+p.name
     p.mark_upgrade();selected.append(p.name+'='+p.candidate.version)
   for p in cache.get_changes():
    assert not p.marked_delete,'Removal forbidden'
    assert p.name not in held,'Held dependency would change'
    assert trusted(p.candidate),'Dependency origin not trusted'
   r.update(phase='installing',packages=selected);save()
   if selected:
    run(['apt-get','--simulate','--no-remove','--only-upgrade','install']+selected,'simulation',120)
    health(name,cfg);assert guests(name)==before,'Guest state changed before installation'
    run(['apt-get','-y','--no-remove','--only-upgrade','-o','Dpkg::Options::=--force-confold','install']+selected,'installation')
   health(name,cfg);assert guests(name)==before,'Guest state changed during update'
   keys=('passwordauthentication ','permitrootlogin ','pubkeyauthentication ')
   assert [l for l in ssh.splitlines() if l.startswith(keys)]==[l for l in command(['sshd','-T']).splitlines() if l.startswith(keys)],'SSH authentication policy drift'
   cache.open(None)
   assert all(cache[item.split('=',1)[0]].installed and cache[item.split('=',1)[0]].installed.version==item.split('=',1)[1] for item in selected),'Requested package version not installed'
   kernels=[p.name.removeprefix('proxmox-kernel-').removesuffix('-signed') for p in cache if p.is_installed and re.match(r'^proxmox-kernel-\d+\.\d+\.\d+-\d+-pve-signed$',p.name)]
   running=command(['uname','-r']);latest=sorted(kernels,key=lambda s:[int(x) for x in re.findall(r'\d+',s)])[-1] if kernels else running
   r.update(phase='healthy',completed_at=time.time(),package_count=len(selected),guests_unchanged=True,running_kernel=running,newest_installed_kernel=latest,kernel_activation_pending=running!=latest);save()
  except Exception as e:
   r.update(phase='held_or_failed',completed_at=time.time(),error=str(e) if isinstance(e,AssertionError) else type(e).__name__);save();print(json.dumps(r));raise SystemExit(1)
  subprocess.run(['logger','-t','daemon-hypervisor-update',name+': '+r['phase']],capture_output=True);print(json.dumps(r))
if __name__=='__main__':main()
