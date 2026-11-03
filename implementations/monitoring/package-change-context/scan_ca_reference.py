"""Commissioning-only complete scan for pinned official CA reference data."""
import argparse,datetime,hashlib,json,os,pathlib,re,subprocess,time
from build_ca_reference import PACKAGES

def run(args,timeout):return subprocess.run(['nice','-n','19','ionice','-c','3',*args],capture_output=True,text=True,timeout=timeout)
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

def main(root):
 memory=dict(s.split(':',1) for s in pathlib.Path('/proc/meminfo').read_text().splitlines())
 if int(memory['MemAvailable'].split()[0])<3*1024**2:raise ScanRejected('Scanner memory reserve unavailable')
 q=run(['clamscan','--version'],15)
 try:age=(datetime.datetime.now()-datetime.datetime.strptime(q.stdout.strip().split('/')[2],'%a %b %d %H:%M:%S %Y')).total_seconds()
 except (IndexError,ValueError):raise ScanRejected('Definition age unavailable') from None
 if q.returncode or not 0<=age<=48*3600:raise ScanRejected('Definitions stale')
 results=[]
 for version,digest in PACKAGES.items():
  p=root/('ca-certificates-'+version+'.noarch.rpm')
  if hashlib.sha256(p.read_bytes()).hexdigest()!=digest:raise ScanRejected('Pinned package differs')
  result=scan_update_artifact('clamscan',p);result.update(version=version,observed_at=time.time(),definition_age_seconds=age);receipt=p.with_suffix('.scan.json')
  if receipt.is_symlink():raise ScanRejected('Unsafe receipt')
  tmp=receipt.with_suffix('.pending');fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
  with os.fdopen(fd,'w') as f:json.dump(result,f)
  os.replace(tmp,receipt);results.append(result)
 return results
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('reference_directory',type=pathlib.Path);a=p.parse_args();print(json.dumps({'scans':main(a.reference_directory)}))
