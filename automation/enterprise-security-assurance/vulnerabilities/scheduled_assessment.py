#!/usr/bin/python3
"""Enterprise-only passive package assessment. No patching, exploits or guest power actions."""
import base64,gzip,collections,datetime,fcntl,hashlib,json,os,pathlib,shlex,shutil,subprocess,time
import sys
sys.path.insert(0,'/usr/local/libexec')
from daemon_kernel_applicability import classify,describe
import daemon_package_observers as package_observers
BASE=pathlib.Path('/var/lib/daemon/enterprise-vulnerability-monitor')
PUBLIC=pathlib.Path('/opt/daemon/state/phoenix/enterprise-vulnerabilities-current.json')
ENGINE='/opt/daemon/phoenix-tools/engines/trivy'
ENGINE_SHA='1f889576636db0623539cb339df7d06c40ebf39e7919489eafa1160e29808f19'
CACHE='/var/lib/phoenix-tools/trivy-cache'
TARGETS=[('CTRL-01', None, None), ('FORGE-01', '192.168.80.10', None), ('DAEMON-LOG-01', '192.168.80.21', None), ('DAEMON-MON-01', '192.168.80.22', None), ('DAEMON-CA-ISSUING', '192.168.80.20', None), ('DAEMON-GIT-01', '192.168.80.10', 541), ('DAEMON-OPS-01', '192.168.80.10', 540), ('PLEX-01', '192.168.20.25', None), ('MEDIA-OPS-01', '192.168.20.26', None), ('MEDIA-DOWNLOAD-01', '192.168.70.26', None), ('ARGUS-01', '192.168.80.12', None)]
ALLOWED=('etc/os-release','etc/debian_version','etc/redhat-release','etc/system-release','var/lib/dpkg/status','usr/lib/sysimage/rpm/rpmdb.sqlite','var/lib/rpm/rpmdb.sqlite')
COLLECT=r'''import pathlib,json,sqlite3,base64,subprocess,gzip,tempfile
files={}
for n in ['etc/os-release','etc/debian_version','etc/redhat-release','etc/system-release','var/lib/dpkg/status']:
 p=pathlib.Path('/'+n)
 if p.is_file():files[n]=base64.b64encode(gzip.compress(p.read_bytes())).decode()
if 'var/lib/dpkg/status' not in files:
 for n in ['usr/lib/sysimage/rpm/rpmdb.sqlite','var/lib/rpm/rpmdb.sqlite']:
  p=pathlib.Path('/'+n)
  if p.is_file():
   with tempfile.TemporaryDirectory(prefix='daemon-package-metadata-',dir='/var/tmp') as temp:
    backup=pathlib.Path(temp)/'rpm.sqlite';source=sqlite3.connect('file:'+str(p)+'?mode=ro',uri=True);dest=sqlite3.connect(str(backup));source.backup(dest);dest.close();source.close();files[n]=base64.b64encode(gzip.compress(backup.read_bytes())).decode()
   break
print(json.dumps({'files':files,'running_kernel':subprocess.check_output(['uname','-r'],text=True).strip()}))
'''
def atomic(path,data,mode=0o600):
 tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(data));tmp.chmod(mode);os.replace(tmp,path)
def summarize(data):
 packages=sum(len(g.get('Packages') or []) for g in data.get('Results',[]));found={}
 for group in data.get('Results',[]):
  for f in group.get('Vulnerabilities') or []:
   item={k:str(f.get(k,'') or '')[:200] for k in ('VulnerabilityID','PkgName','InstalledVersion','FixedVersion','Severity','Status')};found[(item['VulnerabilityID'],item['PkgName'],item['InstalledVersion'])]=item
 findings=list(found.values());return packages,findings

def collect(target):
 if isinstance(target,dict):return package_observers.collect(target)
 name,address,vmid=target;args=['python3','-c',COLLECT]
 if vmid:args=['qm','guest','exec',str(vmid),'--timeout','30','--',*args]
 if address:args=['ssh','-F','/dev/null','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=5','root@'+address,shlex.join(args)]
 p=subprocess.run(args,capture_output=True,text=True,timeout=45);assert p.returncode==0 and len(p.stdout)<128*1024*1024
 d=json.loads(p.stdout)
 if vmid:assert d.get('exitcode')==0;d=json.loads(d['out-data'])
 assert set(d['files'])<=set(ALLOWED);return d

def main():
 os.umask(0o077);BASE.mkdir(parents=True,exist_ok=True,mode=0o700)
 with (BASE/'lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  if pathlib.Path('/etc/daemon/vulnerability-scan-maintenance').exists():return
  now=time.time();run=BASE/str(int(now));run.mkdir(mode=0o700)
  try:previous=json.loads((BASE/'previous-findings.json').read_text())
  except (OSError,ValueError):previous={}
  result={'available':False,'observed_at':now,'state':'running','scope':'Enterprise installed OS packages; no exploit scans or automatic reboots','hosts':[],'excluded':['Range','Sandbox','offline Root CA'],'gaps':['Wazuh manager package scan uses a separate access path and is not included','Cerberus, RelayX and TrueNAS require vendor-specific assessments','Application dependencies and embedded runtimes require separate artifact scans']}
  try:
   assert hashlib.sha256(pathlib.Path(ENGINE).read_bytes()).hexdigest()==ENGINE_SHA,'Scanner has not passed the expected artifact review'
   db=json.loads(pathlib.Path(CACHE+'/db/metadata.json').read_text());stamp=datetime.datetime.fromisoformat(db['UpdatedAt'].replace('Z','+00:00')).timestamp();assert 0<=now-stamp<86400,'Vulnerability database is stale'
   result['database_updated_at']=stamp;next_findings=dict(previous)
   targets=list(TARGETS)+package_observers.targets()
   result['expected_hosts']=len(targets)
   result['gaps']=[g for g in result['gaps'] if g!='Wazuh manager package scan uses a separate access path and is not included']
   for target in targets:
    name=target['name'] if isinstance(target,dict) else target[0]
    try:
     captured=collect(target);dest=run/name;dest.mkdir(mode=0o700)
     for rel,raw in package_observers.decode(captured['files']).items():
      p=dest/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
     out=run/(name+'.json');p=subprocess.run(['nice','-n','15',ENGINE,'--cache-dir',CACHE,'rootfs','--scanners','vuln','--skip-db-update','--skip-java-db-update','--offline-scan','--list-all-pkgs','--parallel','1','--timeout','120s','--format','json','--output',str(out),str(dest)],capture_output=True,text=True,timeout=140,env={**os.environ,'GOMAXPROCS':'2'});assert p.returncode==0
     packages,findings=summarize(json.loads(out.read_text()));assert packages>0,'No packages enumerated'
     keys={x['VulnerabilityID']+'|'+x['PkgName']+'|'+x['InstalledVersion'] for x in findings};old=set(previous.get(name,[]));next_findings[name]=sorted(keys)
     rank={'CRITICAL':0,'HIGH':1,'MEDIUM':2,'LOW':3,'UNKNOWN':4};top=sorted(findings,key=lambda x:(not bool(x['FixedVersion']),rank.get(x['Severity'],5),x['PkgName'],x['VulnerabilityID']))[:20]
     row={'name':name,'state':'assessed','observed_at':time.time(),'packages':packages,'finding_count':len(findings),'unique_cves':len({x['VulnerabilityID'] for x in findings}),'severity_counts':dict(collections.Counter(x['Severity'] for x in findings)),'fix_available':sum(bool(x['FixedVersion']) for x in findings),'new_findings':len(keys-old) if name in previous else None,'no_longer_matched':len(old-keys) if name in previous else None,'running_kernel':captured['running_kernel'],'examples':top,'interpretation':'Package matches require exposure review. Installed older kernels may be inactive; a kernel update does not fix the running kernel until activation.'}
     row['kernel_applicability']=classify(findings,captured['running_kernel'])
     row['interpretation']+=describe(row['kernel_applicability'])
     shutil.rmtree(dest)
    except Exception as e:row={'name':name,'state':'assessment-failed','observed_at':time.time(),'error':type(e).__name__}
    result['hosts'].append(row)
   result.update(available=True,state='assessed' if all(x['state']=='assessed' for x in result['hosts']) else 'partial',completed_at=time.time());atomic(BASE/'previous-findings.json',next_findings)
  except Exception as e:result.update(state='unavailable',error=type(e).__name__,completed_at=time.time())
  atomic(run/'summary.json',result);atomic(PUBLIC,result,0o640)
  for p in BASE.iterdir():
   if p.is_dir() and not p.is_symlink() and p.name.isdigit() and now-int(p.name)>30*86400:shutil.rmtree(p)
  subprocess.run(['logger','-t','daemon-vulnerability-monitor','-p','daemon.warning' if result['state']!='assessed' else 'daemon.info','Enterprise package assessment '+result['state']],timeout=5)
  print(json.dumps({'state':result['state'],'hosts':len(result['hosts'])}))
if __name__=='__main__':main()
