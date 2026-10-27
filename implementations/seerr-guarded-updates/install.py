#!/usr/bin/python3
"""On-host upgrade of an EXISTING Seerr updater; not an OS/application bootstrap."""
import argparse, fcntl, hashlib, json, os, pathlib, pwd, shutil, subprocess, time
from seerr_transaction import atomic, validate_layout

ROOT=pathlib.Path(__file__).resolve().parent
STATE=pathlib.Path('/var/lib/daemon/seerr-auto-update')
MAP={
 'daemon-seerr-auto-update':('/usr/local/sbin/daemon-seerr-auto-update',0o755),
 'daemon-seerr-auto-update.service':('/etc/systemd/system/daemon-seerr-auto-update.service',0o644),
 'daemon-seerr-auto-update.timer':('/etc/systemd/system/daemon-seerr-auto-update.timer',0o644),
 **{n:('/usr/local/lib/daemon/'+n,0o644) for n in ['seerr_overlay.py','seerr_artifact.py','seerr_service_health.py','seerr_transaction.py','seerr_candidate.py']},
 **{'profiles/v3.5.1/'+n:('/etc/daemon/seerr-update-overlays/v3.5.1/'+n,0o600) for n in ['manifest.json','package.json','pnpm-lock.yaml','.pnpmfile.cjs','candidate-compat.cjs']}}
def digest(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def command(*a):
 p=subprocess.run(a,capture_output=True,text=True,timeout=30)
 if p.returncode:raise RuntimeError('Installer service validation failed; inspect local checkpoint')
 return p.stdout.strip()
def secure(p):
 p=pathlib.Path(p);st=p.lstat()
 if not p.is_dir() or p.is_symlink() or st.st_uid!=0 or st.st_mode&0o022:raise RuntimeError('Protected parent required')
def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--expected-updater-sha256');parser.add_argument('--run-now',action='store_true');parser.add_argument('--rollback',type=pathlib.Path);args=parser.parse_args()
 if os.geteuid()!=0:raise SystemExit('Run the installer as root after reviewing the bundle')
 os.umask(0o077);secure(STATE);lock=(STATE/'lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 if command('systemctl','show','daemon-seerr-auto-update.service','-p','ActiveState','--value') in ['active','activating','deactivating']:raise RuntimeError('Updater must be inactive')
 if args.rollback:
  cp=args.rollback
  if cp.parent!=pathlib.Path('/var/backups/daemon') or not cp.name.startswith('seerr-install-'):raise RuntimeError('Unexpected installer checkpoint')
  secure(cp);m=json.loads((cp/'manifest.json').read_text())
  if set(m)!=set(MAP):raise RuntimeError('Unexpected rollback scope')
  for n,(target,mode) in MAP.items():
   if digest(target)!=m[n]['after']:raise RuntimeError('Current source changed; rollback held')
   if m[n]['before'] is not None and digest(cp/'old'/n)!=m[n]['before']:raise RuntimeError('Checkpoint integrity failed')
  for n,(target,mode) in MAP.items():
   if m[n]['before'] is None:pathlib.Path(target).unlink()
   else:atomic(target,(cp/'old'/n).read_bytes(),m[n]['mode'])
  command('systemctl','daemon-reload');print(json.dumps({'source_rollback':True,'application_rollback':False}));return
 updater=pathlib.Path(MAP['daemon-seerr-auto-update'][0])
 if not args.expected_updater_sha256 or digest(updater)!=args.expected_updater_sha256:raise RuntimeError('Explicit current updater digest required; source mismatch')
 if command('systemctl','show','seerr','-p','User','--value')!='seerr':raise RuntimeError('Unexpected service identity')
 if command('systemctl','show','seerr','-p','ActiveState','--value')!='active':raise RuntimeError('Existing requester must be healthy')
 validate_layout('/var/lib/media-automation/seerr',pwd.getpwnam('seerr').pw_uid)
 manifest={}
 for n in MAP:
  p=ROOT/n
  if p.is_symlink() or not p.is_file():raise RuntimeError('Unreviewed bundle layout')
  if n.endswith('.py') or n=='daemon-seerr-auto-update':compile(p.read_text(),str(p),'exec')
 cp=pathlib.Path('/var/backups/daemon')/('seerr-install-'+str(time.time_ns()));cp.mkdir(mode=0o700,parents=True)
 for n,(target,mode) in MAP.items():
  p=pathlib.Path(target);p.parent.mkdir(parents=True,exist_ok=True,mode=0o700 if '/seerr-update-overlays/' in target else 0o755);secure(p.parent)
  if p.is_symlink():raise RuntimeError('Unsafe target')
  previous=digest(p) if p.exists() else None
  manifest[n]={'before':previous,'after':digest(ROOT/n),'mode':p.stat().st_mode&0o777 if p.exists() else None}
  if previous is not None:
   copy=cp/'old'/n;copy.parent.mkdir(parents=True,exist_ok=True,mode=0o700);shutil.copy2(p,copy)
 atomic(cp/'manifest.json',json.dumps(manifest).encode())
 try:
  for n,(target,mode) in MAP.items():atomic(target,(ROOT/n).read_bytes(),mode)
  if pathlib.Path('/usr/sbin/restorecon').exists():command('/usr/sbin/restorecon',*[p for p,_ in MAP.values()])
  command('systemctl','daemon-reload');command('systemd-analyze','verify',MAP['daemon-seerr-auto-update.service'][0])
 except Exception:
  for n,(target,mode) in MAP.items():
   if manifest[n]['before'] is None:pathlib.Path(target).unlink(missing_ok=True)
   else:atomic(target,(cp/'old'/n).read_bytes(),manifest[n]['mode'])
  command('systemctl','daemon-reload');raise
 lock.close()
 if args.run_now:command('systemctl','start','--no-block','daemon-seerr-auto-update.service')
 print(json.dumps({'checkpoint':str(cp),'source_installed':True,'application_restarted_by_installer':False,'scheduled_run_requested':args.run_now}))
if __name__=='__main__':main()
