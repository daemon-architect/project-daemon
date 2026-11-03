#!/usr/bin/python3
"""Official stable Plex updater. Never force a reboot or downgrade."""
import configparser,fcntl,json,os,pathlib,re,shutil,subprocess,time,urllib.request,xml.etree.ElementTree as E
ROOT=pathlib.Path('/var/lib/daemon/plex-stable-update')
FEED='https://plex.tv/api/downloads/5.json'
def version(v):
 if not re.fullmatch(r'\d+\.\d+\.\d+\.\d+-[0-9a-f]+',v):raise ValueError('Unsupported stable version format')
 return tuple(map(int,v.split('-')[0].split('.')))
def run(a,timeout=30):return subprocess.run(a,capture_output=True,text=True,timeout=timeout)
def identity():
 return E.fromstring(urllib.request.urlopen('http://127.0.0.1:32400/identity',timeout=10).read()).get('version')
def sessions():
 p=pathlib.Path('/var/lib/plexmediaserver/Library/Application Support/Plex Media Server/Preferences.xml')
 token=E.parse(p).getroot().get('PlexOnlineToken');assert token,'Missing local authentication'
 req=urllib.request.Request('http://127.0.0.1:32400/status/sessions',headers={'X-Plex-Token':token})
 with urllib.request.urlopen(req,timeout=10) as r:return int(E.fromstring(r.read()).get('size','-1'))
class ScanRejected(RuntimeError):pass
MAX_ARTIFACT_BYTES=384*1024**2
def scan_update_artifact(scanner,path,runner=run):
 """Require an explicit complete clean result for the same protected artifact."""
 import hashlib,stat
 def identity(s):return s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns
 def inspect():
  try:
   s=path.lstat()
   if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.geteuid() or s.st_mode&0o022 or s.st_nlink!=1:raise ScanRejected('Update artifact ownership or type is unsafe')
   if not 0<s.st_size<=MAX_ARTIFACT_BYTES:raise ScanRejected('Update artifact exceeds the complete-scan file limit')
   fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
   with os.fdopen(fd,'rb') as stream:
    before=os.fstat(stream.fileno());digest=hashlib.file_digest(stream,'sha256').hexdigest();after=os.fstat(stream.fileno())
   if identity(s)!=identity(before) or identity(before)!=identity(after) or identity(after)!=identity(path.lstat()):raise ScanRejected('Update artifact changed while it was inspected')
   return identity(s),digest
  except OSError:raise ScanRejected('Update artifact could not be completely inspected') from None
 before,digest=inspect()
 args=[scanner,'--alert-exceeds-max=yes','--alert-encrypted=yes','--max-filesize=384M','--max-scansize=2048M','--max-files=20000','--max-recursion=32','--max-scantime=300000','--no-summary',str(path)]
 try:result=runner(args,timeout=360)
 except (OSError,subprocess.TimeoutExpired):raise ScanRejected('Antivirus scan failed or timed out') from None
 text=result.stdout+'\n'+result.stderr
 if result.returncode!=0 or re.search(r'(?i)\b(?:warning|error|found|skipped)\b|Heuristics\.Limits\.Exceeded',text) or not result.stdout.strip().endswith(': OK'):raise ScanRejected('Antivirus scan did not establish a complete clean result')
 after,new_digest=inspect()
 if after!=before or new_digest!=digest:raise ScanRejected('Update artifact changed during its antivirus scan')
 return {'state':'passed','complete_clean_result':True,'sha256':digest,'bytes':before[2],'limit_alerts_enabled':True,'encrypted_archive_alerts_enabled':True}

def main():
 ROOT.mkdir(mode=0o700,parents=True,exist_ok=True)
 with (ROOT/'lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  state={'observed_at':time.time(),'state':'checking','reboot_performed':False}
  def save():
   p=ROOT/'current.tmp';p.write_text(json.dumps(state,indent=2));p.chmod(0o600);p.replace(ROOT/'current.json')
  def hold(reason):state.update(state='held',reason=reason);save()
  save()
  try:
   current=identity()
   with urllib.request.urlopen(FEED,timeout=25) as r:
    raw=r.read(2000001);assert len(raw)<=2000000;latest=json.loads(raw)['computer']['Linux']['version']
   state.update(running_version=current,latest_version=latest)
   if version(current)>=version(latest):state.update(state='current',reason='Running version meets the official public release');save();return
   state['update_available']=True;save()
   if version(current)[0]!=version(latest)[0]:hold('Major release requires deliberate compatibility review');return
   if run(['/usr/local/sbin/daemon-update-permit']).returncode:hold('Maintenance, recovery or expiring authorization gate closed');return
   if sessions()!=0:hold('Playback active or session count unavailable');return
   if shutil.disk_usage('/').free<5*1024**3:hold('Less than 5 GiB root headroom');return
   if not run(['systemctl','is-active','--quiet','plexmediaserver']).returncode==0:hold('Service unhealthy before update');return
   cfg=configparser.ConfigParser();cfg.read('/etc/yum.repos.d/plex.repo')
   assert cfg['PlexRepo']['baseurl'].rstrip('/')=='https://repo.plex.tv/rpm'
   assert cfg['PlexRepo'].get('gpgcheck')=='1','Package signature enforcement unavailable'
   if run(['pgrep','-x','dnf|rpm|yum']).returncode==0:hold('Package transaction already active');return
   work=ROOT/str(time.time_ns());work.mkdir(mode=0o700)
   target='plexmediaserver-'+latest
   base=['dnf','-y','--refresh','--disablerepo=*','--enablerepo=PlexRepo','--setopt=gpgcheck=1','--setopt=localpkg_gpgcheck=1','--setopt=PlexRepo.skip_if_unavailable=False']
   p=run(base+['--downloadonly','--downloaddir='+str(work),'upgrade',target],900)
   (work/'download.log').write_text(p.stdout+p.stderr);assert p.returncode==0,'Official package download failed'
   rpms=list(work.glob('*.rpm'));assert len(rpms)==1,'Unexpected package set'
   q=run(['rpm','-qp','--qf','%{NAME} %{VERSION}-%{RELEASE} %{ARCH}',str(rpms[0])]);assert q.returncode==0 and q.stdout.strip()=='plexmediaserver '+latest+' x86_64','Package identity mismatch'
   q=run(['rpmkeys','--checksig',str(rpms[0])]);assert q.returncode==0 and 'signatures OK' in q.stdout,'Package signature failed'
   scanner=shutil.which('clamscan')
   if not scanner:hold('Downloaded package retained; malware scanner unavailable');return
   databases=[p for p in pathlib.Path('/var/lib/clamav').glob('daily.*') if p.suffix in ['.cld','.cvd']]
   if not databases or time.time()-max(p.stat().st_mtime for p in databases)>48*3600:hold('Malware signatures older than 48 hours');return
   state['artifact_scan']=scan_update_artifact(scanner,rpms[0]);save()
   if run(['/usr/local/sbin/daemon-update-permit']).returncode or sessions()!=0:hold('Gate changed before installation');return
   # Existing verified VM recovery is required by the permit issuer. Preserve local preferences too.
   prefs=pathlib.Path('/var/lib/plexmediaserver/Library/Application Support/Plex Media Server/Preferences.xml')
   shutil.copy2(prefs,work/'Preferences.xml');(work/'Preferences.xml').chmod(0o600)
   state.update(state='installing',previous_version=current);save()
   q=run(['dnf','-y','--disablerepo=*','--setopt=localpkg_gpgcheck=1','install',str(rpms[0])],600)
   (work/'install.log').write_text(q.stdout+q.stderr);assert q.returncode==0,'Package installation failed'
   for attempt in range(30):
    try:
     observed=identity()
     if observed==latest:break
    except Exception:pass
    time.sleep(2)
   else:raise RuntimeError('Installed release did not pass running-version health check')
   assert sessions()>=0,'Authenticated service health failed'
   state.update(state='updated',running_version=observed,completed_at=time.time(),reason='Signed official release and authenticated API verified');save()
  except Exception as e:
   state.update(state='failed',reason=str(e) if isinstance(e,ScanRejected) else 'Update check or verification failed; inspect protected local logs',error_type=type(e).__name__);save();raise
if __name__=='__main__':main()
