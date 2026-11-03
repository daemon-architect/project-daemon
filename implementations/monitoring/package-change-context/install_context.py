"""Install the known-owner context module/reference; no restart or baseline change."""
import argparse,ast,hashlib,json,os,pathlib,shutil,stat,subprocess,time
from provenance_context import REFERENCE_SHA256
WORKER=pathlib.Path('/usr/local/sbin/daemon-integrity-triage')
BASE='006eaf7f37bed93a386117b188b4975b244bd369265320798cdc8457a1029c63'
INSTALLED='9d7c08d556201438ddc5aa26589245b53ef8ff3f8e04101970371766ee547cb8'
MODULE=pathlib.Path('/usr/local/lib/daemon/provenance_context.py')
REFERENCE=pathlib.Path('/usr/local/share/daemon/ca-retirement-reference.json')

def candidate(raw):
 s=raw.decode();anchor="    out['validation']=enrich(details)"
 if s.count(anchor)!=1 or 'from provenance_context import collect' in s:raise ValueError('Unexpected triage source')
 return s.replace(anchor,anchor+"\n    from provenance_context import collect\n    out['validation']['provenance_context']=collect(details)",1).encode()

def install(source,apply=False):
 if os.geteuid()!=0:raise ValueError('Root required')
 raw=WORKER.read_bytes();existing=hashlib.sha256(raw).hexdigest();module=(source/'provenance_context.py').read_bytes();reference=(source/'ca-retirement-reference.json').read_bytes()
 if hashlib.sha256(reference).hexdigest()!=REFERENCE_SHA256:raise ValueError('Reference differs')
 ast.parse(module);already=existing==INSTALLED and MODULE.exists() and MODULE.read_bytes()==module and REFERENCE.exists() and REFERENCE.read_bytes()==reference and b"from provenance_context import collect" in raw
 if existing!=BASE and not already:raise ValueError('Unknown triage source')
 for p in [WORKER,MODULE,REFERENCE]:
  if p.exists() or p.is_symlink():
   s=p.lstat()
   if not stat.S_ISREG(s.st_mode) or s.st_uid!=0 or s.st_mode&0o022 or s.st_nlink!=1:raise ValueError('Unsafe destination')
 for p in [MODULE.parent,REFERENCE.parent]:
  if p.exists():
   s=p.lstat()
   if not stat.S_ISDIR(s.st_mode) or s.st_uid!=0 or s.st_mode&0o022:raise ValueError('Unsafe parent')
 active=subprocess.check_output(['systemctl','show','daemon-integrity-triage.service','-p','ActiveState','--value'],text=True).strip()
 if active in ['active','activating','deactivating']:raise ValueError('Native owner busy')
 if not apply or already:return {'eligible':True,'already_installed':already,'changed':False}
 if MODULE.exists() or REFERENCE.exists():raise ValueError('Unexpected prior destination')
 worker=candidate(raw);ast.parse(worker);cp=pathlib.Path('/var/backups/daemon')/('provenance-context-'+str(time.time_ns()));cp.mkdir(mode=0o700);shutil.copy2(WORKER,cp/WORKER.name)
 baselines={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in pathlib.Path('/var/lib/aide').glob('*.gz')}
 def put(p,data,mode):
  p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_name(p.name+'.context-pending');fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode)
  with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
  os.chmod(tmp,mode);os.replace(tmp,p)
 try:
  put(MODULE,module,0o644);put(REFERENCE,reference,0o444);put(WORKER,worker,stat.S_IMODE(WORKER.stat().st_mode))
  if any(hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()!=h for p,h in baselines.items()):raise ValueError('Baseline changed')
 except Exception:
  put(WORKER,raw,stat.S_IMODE((cp/WORKER.name).stat().st_mode))
  for p in [MODULE,REFERENCE]:
   if p.exists():p.unlink()
  raise
 receipt={'eligible':True,'already_installed':False,'changed':True,'checkpoint':str(cp),'worker_before':BASE,'worker_after':hashlib.sha256(worker).hexdigest(),'module_sha256':hashlib.sha256(module).hexdigest(),'reference_sha256':REFERENCE_SHA256,'baselines':baselines,'no_application_restart':True}
 (cp/'manifest.json').write_text(json.dumps(receipt,indent=2));return receipt
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source',type=pathlib.Path,default=pathlib.Path(__file__).parent);p.add_argument('--apply',action='store_true');a=p.parse_args();print(json.dumps(install(a.source,a.apply)))
