#!/usr/bin/python3
"""Coherent fixed-role functional upgrade; existing credentials and cohort stay intact."""
import argparse,fcntl,grp,hashlib,json,os,pathlib,shutil,stat,subprocess,tempfile,time
import install as kit
from functional_transport import load_config,protected_file
from policy import validate,dropin

def active(unit):return subprocess.run(['systemctl','is-active','--quiet',unit],capture_output=True,timeout=10).returncode==0

def idle(unit,seconds=190):
 deadline=time.monotonic()+seconds
 while True:
  state=subprocess.run(['systemctl','is-active',unit],capture_output=True,text=True,timeout=10).stdout.strip()
  if state not in ['active','activating','deactivating','reloading']:return
  if time.monotonic()>=deadline:raise ValueError('Functional observation did not finish naturally')
  time.sleep(.5)

def replace(path,raw,mode,gid=0):
 fd,name=tempfile.mkstemp(prefix='.functional-cutover-',dir=path.parent)
 try:
  os.fchmod(fd,mode);os.fchown(fd,0,gid)
  with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
  os.replace(name,path)
 finally:
  if os.path.exists(name):os.unlink(name)

def signature(path):
 st=path.stat();return (st.st_uid,st.st_gid,st.st_mode,st.st_size,st.st_ino,st.st_mtime_ns)

def upgrade(expected,candidate):
 assert os.geteuid()==0;assert set(expected)=={'worker','probe','unit','timer'}
 oldpaths={'worker':pathlib.Path('/usr/local/sbin/daemon-functional-assurance'),'probe':pathlib.Path('/usr/local/lib/daemon/functional_probe.py'),'unit':kit.UNIT,'timer':kit.TIMER}
 for name,path in oldpaths.items():
  st=path.lstat();assert stat.S_ISREG(st.st_mode) and st.st_uid==0 and not st.st_mode&0o022;assert hashlib.sha256(path.read_bytes()).hexdigest()==expected[name],'Original functional source drift'
 assert active(kit.TIMER.name) and subprocess.check_output(['systemctl','is-enabled',kit.TIMER.name],text=True).strip()=='enabled'
 assert kit.LEGACY.is_file() and not kit.LEGACY.is_symlink() and kit.LEGACY.stat().st_uid==0
 assert not any(p.exists() or p.is_symlink() for p in [kit.TRANSPORT,kit.STATE,kit.POLICY,pathlib.Path('/usr/local/lib/daemon/functional_transport.py')])
 cfg=json.loads(protected_file(kit.CONFIG,65536,True).read_text());entry=json.loads(protected_file(candidate,32768,True).read_text());assert set(entry)=={'transport','resolvers'};transport=entry['transport'];peers=validate(cfg,transport,entry['resolvers'])
 # Validate protected paths and host pins through a temporary configuration, without copying keys.
 with tempfile.TemporaryDirectory(prefix='functional-upgrade-preflight-') as directory:
  path=pathlib.Path(directory)/'transport.json';path.write_text(json.dumps(transport));path.chmod(0o600);load_config(path)
 protected={str(p):signature(p) for p in [kit.CONFIG,pathlib.Path(cfg['root_ca']),pathlib.Path(transport['identity_file']),pathlib.Path(transport['known_hosts_file'])]}
 rows=kit.payload();assert hashlib.sha256((kit.B/kit.TIMER.name).read_bytes()).hexdigest()==expected['timer'],'Timer change is outside this upgrade';cp=pathlib.Path('/var/backups/daemon')/('functional-transport-'+str(time.time_ns()));cp.mkdir(mode=0o700)
 prior=json.loads(kit.LEGACY.read_text());assert prior['state']=='healthy' and len(prior['checks'])==32;cohort={x['id'] for x in prior['checks']};before={};written={};linked=False;configured=False;created_state=False
 lock=pathlib.Path('/var/lib/daemon/coverage-freshness/lock').open('a');deadline=time.monotonic()+65
 while True:
  try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);break
  except BlockingIOError:
   if time.monotonic()>=deadline:raise ValueError('Independent guardian did not finish naturally')
   time.sleep(.2)
 try:
  kit.run('systemctl','stop',kit.TIMER.name);idle(kit.UNIT.name)
  for name,path in oldpaths.items():assert hashlib.sha256(path.read_bytes()).hexdigest()==expected[name] and not path.is_symlink(),'Concurrent original source drift'
  for path in [oldpaths['worker'],oldpaths['probe'],kit.UNIT,kit.LEGACY]:
   metadata=path.stat();destination=cp/str(path).lstrip('/');destination.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,destination);before[str(path)]=(metadata.st_mode&0o777,metadata.st_gid)
  gid=grp.getgrnam('phoenix-web').gr_gid;kit.STATE.mkdir(mode=0o750);os.chown(kit.STATE,0,gid);created_state=True;kit.put(kit.STATE/'current.json',(json.dumps(kit.unavailable())+'\n').encode(),0o640,gid)
  for row in rows:
   path=pathlib.Path(row['destination']);raw=(kit.B/row['file']).read_bytes();mode=0o755 if path==oldpaths['worker'] else 0o644;replace(path,raw,mode);written[str(path)]=hashlib.sha256(raw).hexdigest()
  kit.put(kit.TRANSPORT,(json.dumps(transport,indent=2)+'\n').encode(),0o600);configured=True
  unit_raw=(kit.B/kit.UNIT.name).read_bytes();replace(kit.UNIT,unit_raw,0o644);written[str(kit.UNIT)]=hashlib.sha256(unit_raw).hexdigest();kit.put(kit.POLICY,dropin(peers).encode(),0o644)
  kit.run('systemd-analyze','verify',str(kit.UNIT),str(kit.TIMER));kit.run('systemctl','daemon-reload');started=time.time();kit.run('systemctl','start',kit.UNIT.name);value=json.loads((kit.STATE/'current.json').read_text());assert value['observed_at']>started and value['state']=='healthy' and len(value['checks'])==32 and {x['id'] for x in value['checks']}==cohort and all(x['state']=='pass' for x in value['checks']);assert value['application_transport']=='explicit_pinned_ssh'
  for path,metadata in protected.items():assert signature(pathlib.Path(path))==metadata,'Protected input changed during upgrade'
  pending=kit.LEGACY.with_name(kit.LEGACY.name+'.functional-link-pending');assert not pending.exists() and not pending.is_symlink();pending.symlink_to(kit.STATE/'current.json');os.replace(pending,kit.LEGACY);linked=True;kit.run('systemctl','start',kit.TIMER.name);assert active(kit.TIMER.name)
  assert all(hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()==digest for path,digest in written.items());assert hashlib.sha256(kit.TIMER.read_bytes()).hexdigest()==expected['timer']
  return {'observed_at':time.time(),'deployed':True,'checks':32,'unchanged_cohort':True,'application_transport':'explicit_pinned_ssh','existing_identity_and_pins_unchanged':True,'ssh_authorization_changed':False,'root_role_unchanged':True,'capabilities_empty':True,'new_recurring_job':False,'timer_unchanged':True,'scope_peers':len(peers),'consumer_link_preserved':True,'api_or_application_restarted':False,'checkpoint':cp.name,'sources':written,'later_natural_cycle_pending':True}
 except Exception:
  kit.run('systemctl','stop',kit.TIMER.name);idle(kit.UNIT.name)
  for target,digest in reversed(list(written.items())):
   path=pathlib.Path(target);assert not path.is_symlink() and hashlib.sha256(path.read_bytes()).hexdigest()==digest,'Concurrent changed source; manual rollback required'
   if target in before:replace(path,(cp/target.lstrip('/')).read_bytes(),*before[target])
   else:path.unlink()
  if linked:replace(kit.LEGACY,(cp/str(kit.LEGACY).lstrip('/')).read_bytes(),*before[str(kit.LEGACY)])
  if kit.POLICY.exists():
   assert kit.POLICY.read_text()==dropin(peers);kit.POLICY.unlink()
  if configured:
   assert json.loads(kit.TRANSPORT.read_text())==transport;kit.TRANSPORT.rename(cp/'failed-transport-configuration.json')
  if created_state:kit.STATE.rename(cp/'failed-derived-state')
  kit.run('systemctl','daemon-reload');kit.run('systemctl','start',kit.TIMER.name);kit.run('systemctl','start',kit.UNIT.name);raise
 finally:lock.close()

def main():
 p=argparse.ArgumentParser();p.add_argument('--baseline',required=True,type=pathlib.Path);p.add_argument('--transport-candidate',required=True,type=pathlib.Path);a=p.parse_args();print(json.dumps(upgrade(json.loads(a.baseline.read_text()),a.transport_candidate)))
if __name__=='__main__':main()
