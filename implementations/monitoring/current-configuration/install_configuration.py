"""Known-owner configuration-validation upgrade, without app restart or baseline acceptance."""
import argparse,ast,hashlib,json,os,pathlib,shutil,stat,subprocess,time
WORKER=pathlib.Path('/usr/local/sbin/daemon-integrity-triage');MODULE=pathlib.Path('/usr/local/lib/daemon/configuration_validation.py')
BEFORE='9d7c08d556201438ddc5aa26589245b53ef8ff3f8e04101970371766ee547cb8'
KNOWN_PREDECESSOR_MODULE='42894bcb99d7604b91d419a5ce838274be2f27f4686daa4d2ccad4c2b256994d'
AFTER='37012aa59e49f2c8b722cbb0406d189a98ccf702730192cc1a1a4802795a8d7d'
def candidate(raw):
 s=raw.decode();anchor="    out['validation']['provenance_context']=collect(details)"
 if s.count(anchor)!=1 or 'from configuration_validation import' in s:raise ValueError('Unexpected native base')
 return s.replace(anchor,anchor+"\n    from configuration_validation import collect as configuration_collect\n    out['validation']['configuration_validation']=configuration_collect(details)",1).encode()

def install(source,apply=False):
 if os.geteuid()!=0:raise ValueError('Root required')
 st=WORKER.lstat()
 if not stat.S_ISREG(st.st_mode) or st.st_uid!=0 or st.st_mode&0o022:raise ValueError('Unsafe native owner')
 raw=WORKER.read_bytes();digest=hashlib.sha256(raw).hexdigest();module=(source/'configuration_validation.py').read_bytes();ast.parse(module)
 previous=MODULE.read_bytes() if MODULE.exists() and not MODULE.is_symlink() else None
 if MODULE.exists() or MODULE.is_symlink():
  ms=MODULE.lstat()
  if not stat.S_ISREG(ms.st_mode) or ms.st_uid!=0 or ms.st_mode&0o022:raise ValueError('Unsafe module owner')
 known_upgrade=digest==AFTER and previous is not None and hashlib.sha256(previous).hexdigest()==KNOWN_PREDECESSOR_MODULE
 already=digest==AFTER and MODULE.is_file() and not MODULE.is_symlink() and MODULE.read_bytes()==module
 if digest!=BEFORE and not already and not known_upgrade:raise ValueError('Unknown native owner')
 active=subprocess.check_output(['systemctl','show','daemon-integrity-triage.service','-p','ActiveState','--value'],text=True).strip()
 if active in ['active','activating','deactivating']:raise ValueError('Native owner busy')
 if not apply or already:return {'eligible':True,'already_installed':already,'changed':False}
 if (MODULE.exists() or MODULE.is_symlink()) and not known_upgrade:raise ValueError('Unexpected module destination')
 worker=raw if known_upgrade else candidate(raw);ast.parse(worker)
 if hashlib.sha256(worker).hexdigest()!=AFTER:raise ValueError('Candidate differs')
 cp=pathlib.Path('/var/backups/daemon')/('configuration-validation-'+str(time.time_ns()));cp.mkdir(mode=0o700);shutil.copy2(WORKER,cp/'worker.before');
 if previous is not None:shutil.copy2(MODULE,cp/'module.before')
 baselines={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in pathlib.Path('/var/lib/aide').glob('*.gz')}
 def put(p,data,mode):
  tmp=p.with_name(p.name+'.configuration-pending');fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode)
  with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
  os.chmod(tmp,mode);os.replace(tmp,p)
 try:
  put(MODULE,module,0o644);put(WORKER,worker,stat.S_IMODE(st.st_mode))
  if any(hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()!=h for p,h in baselines.items()):raise ValueError('Baseline changed')
 except Exception:
  put(WORKER,raw,stat.S_IMODE(st.st_mode))
  if previous is not None:put(MODULE,previous,0o644)
  elif MODULE.exists():MODULE.unlink()
  raise
 receipt={'eligible':True,'changed':True,'checkpoint':str(cp),'worker_before':digest,'known_module_upgrade':known_upgrade,'worker_after':AFTER,'module_sha256':hashlib.sha256(module).hexdigest(),'baselines':baselines};(cp/'manifest.json').write_text(json.dumps(receipt,indent=2));return receipt
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source',type=pathlib.Path,default=pathlib.Path(__file__).parent);p.add_argument('--apply',action='store_true');a=p.parse_args();print(json.dumps(install(a.source,a.apply)))
