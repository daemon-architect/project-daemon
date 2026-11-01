#!/usr/bin/python3
"""Coherent existing-controller cutover; fixed files/units, no credentials changed."""
import argparse,fcntl,hashlib,json,os,pathlib,shutil,stat,subprocess,tempfile,time,ssl,urllib.request
ROOT=pathlib.Path('/opt/daemon/state/phoenix');STATE=pathlib.Path('/var/lib/phoenix-inventory');LEGACY=ROOT/'restore-assurance-current.json'
TARGETS={'infrastructure_inventory.py':'/opt/daemon/phoenix/api/infrastructure_inventory.py','restore_projection.py':'/opt/daemon/phoenix/api/restore_projection.py','server.py':'/opt/daemon/phoenix/api/server.py','monitoring_contracts.py':'/usr/local/lib/daemon/monitoring_contracts.py','coverage_freshness.py':'/usr/local/sbin/daemon-coverage-freshness'}
def command(args,timeout=65):return subprocess.run(args,capture_output=True,text=True,check=True,timeout=timeout)
def active(unit):return subprocess.run(['systemctl','is-active','--quiet',unit],capture_output=True,timeout=10).returncode==0
def wait_idle(unit,limit=65):
 end=time.monotonic()+limit
 while True:
  value=subprocess.run(['systemctl','is-active',unit],capture_output=True,text=True,timeout=10).stdout.strip()
  if value not in ['active','activating','deactivating','reloading']:return
  if time.monotonic()>=end:raise ValueError('Producer did not finish naturally')
  time.sleep(.5)
def replace(path,source,metadata=None):
 fd,name=tempfile.mkstemp(prefix='.restore-provider-',dir=path.parent)
 try:
  os.fchmod(fd,metadata.st_mode&0o777 if metadata else 0o644);os.fchown(fd,metadata.st_uid if metadata else 0,metadata.st_gid if metadata else 0)
  with os.fdopen(fd,'wb') as f:f.write(source);f.flush();os.fsync(f.fileno())
  os.replace(name,path)
 finally:
  if os.path.exists(name):os.unlink(name)
def wait_api(context,limit=15):
 deadline=time.monotonic()+limit
 while True:
  try:
   with urllib.request.urlopen('https://phoenix.daemon.home.arpa:9400/api/v1/session',context=context,timeout=4) as response:
    value=json.loads(response.read(4096));assert response.status==200 and type(value.get('authenticated')) is bool
   return
  except (OSError,ValueError,AssertionError):
   if time.monotonic()>=deadline:raise
   time.sleep(.25)
def run(bundle):
 assert os.geteuid()==0 and set(bundle['files'])==set(TARGETS);before={};written=[];cutover=False;inv_timer=active('phoenix-inventory.timer');old_timer=active('daemon-restore-assurance-publisher.timer');assert inv_timer and old_timer;assert not LEGACY.is_symlink() and LEGACY.is_file() and LEGACY.stat().st_uid==0;assert not (STATE/'restore-assurance.json').exists()
 for name,target in TARGETS.items():
  p=pathlib.Path(target);item=bundle['files'][name];source=item['source'].encode();assert hashlib.sha256(source).hexdigest()==item['sha256'];compile(source,str(p),'exec')
  if item['before_sha256'] is None:assert not p.exists() and not p.is_symlink();before[target]=None
  else:assert p.is_file() and not p.is_symlink() and p.stat().st_uid==0 and hashlib.sha256(p.read_bytes()).hexdigest()==item['before_sha256'];before[target]=p.stat()
 protected={}
 for p in [pathlib.Path('/opt/daemon/phoenix/auth.json'),pathlib.Path('/opt/daemon/phoenix/phoenix-api.env'),pathlib.Path('/etc/daemon/phoenix-inventory/transport.json'),*pathlib.Path('/var/lib/phoenix-inventory/private').glob('*'),*pathlib.Path('/etc/daemon/pki/phoenix').glob('*')]:
  if p.is_file():
   st=p.stat();protected[str(p)]=(st.st_uid,st.st_gid,st.st_mode,st.st_size,st.st_ino,st.st_mtime_ns)
 cp=pathlib.Path('/var/backups/daemon')/('restricted-recovery-controller-'+str(time.time_ns()));cp.mkdir(mode=0o700)
 for target,metadata in before.items():
  if metadata:
   p=pathlib.Path(target);q=cp/target.lstrip('/');q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q)
 guard_lock=pathlib.Path('/var/lib/daemon/coverage-freshness/lock').open('a');deadline=time.monotonic()+65
 while True:
  try:fcntl.flock(guard_lock,fcntl.LOCK_EX|fcntl.LOCK_NB);break
  except BlockingIOError:
   if time.monotonic()>=deadline:raise ValueError('Coverage guard did not finish naturally')
   time.sleep(.2)
 try:
  command(['systemctl','stop','phoenix-inventory.timer']);wait_idle('phoenix-inventory.service')
  for name in ['restore_projection.py','infrastructure_inventory.py','server.py','monitoring_contracts.py','coverage_freshness.py']:
   p=pathlib.Path(TARGETS[name]);item=bundle['files'][name]
   if item['before_sha256'] is None:assert not p.exists() and not p.is_symlink()
   else:assert not p.is_symlink() and hashlib.sha256(p.read_bytes()).hexdigest()==item['before_sha256']
   replace(p,item['source'].encode(),before[str(p)]);written.append(str(p))
  command(['systemctl','start','phoenix-inventory.service']);value=json.loads((STATE/'restore-assurance.json').read_text());inventory=json.loads((STATE/'current.json').read_text());ctrl=next(p for p in value['profiles'] if p['id']=='ctrl');assert inventory['status']=='current' and not inventory.get('error') and value['available'] and value['state']=='healthy' and len(value['profiles'])==4 and ctrl['current'] and ctrl['identity_recovery']['state']=='verified';assert time.time()-value['observed_at']<120
  command(['systemctl','stop','daemon-restore-assurance-publisher.timer']);wait_idle('daemon-restore-assurance-publisher.service',45);shutil.copy2(LEGACY,cp/'restore-assurance.before.json');metadata=LEGACY.stat();pending=LEGACY.with_name(LEGACY.name+'.dedicated-link-pending');assert not pending.exists();pending.symlink_to(STATE/'restore-assurance.json');os.replace(pending,LEGACY);cutover=True;command(['systemctl','disable','daemon-restore-assurance-publisher.timer']);command(['systemctl','start','phoenix-inventory.timer']);command(['systemctl','restart','phoenix-api.service']);command(['systemctl','restart','daemon-control-exporter.service']);assert active('phoenix-api.service')
  context=ssl.create_default_context(cafile='/etc/daemon/pki/phoenix/root-ca.crt')
  wait_api(context)
  for path,metadata_before in protected.items():
   st=pathlib.Path(path).stat();assert (st.st_uid,st.st_gid,st.st_mode,st.st_size,st.st_ino,st.st_mtime_ns)==metadata_before
  assert LEGACY.is_symlink() and LEGACY.resolve()==STATE/'restore-assurance.json';assert not active('daemon-restore-assurance-publisher.timer');assert not active('daemon-restore-assurance-publisher.service')
  return {'deployed':True,'observed_at':time.time(),'current':True,'profiles':len(value['profiles']),'guests':len(inventory['guests']),'identity_checks':len(ctrl['identity_recovery']['checks']),'dedicated_source_and_consumer_link':True,'old_publisher_timer_disabled':True,'protected_input_metadata_unchanged':True,'private_material_read_by_upgrade':False,'native_restore_worker_or_schedule_changed':False,'new_recurring_unit':False,'checkpoint':cp.name,'sources':{target:hashlib.sha256(pathlib.Path(target).read_bytes()).hexdigest() for target in TARGETS.values()}}
 except Exception:
  command(['systemctl','stop','phoenix-inventory.timer']);wait_idle('phoenix-inventory.service')
  for target in reversed(written):
   p=pathlib.Path(target);name=next(n for n,t in TARGETS.items() if t==target);assert not p.is_symlink() and hashlib.sha256(p.read_bytes()).hexdigest()==bundle['files'][name]['sha256'],'Concurrent source change; rollback requires review'
   if before[target]:replace(p,(cp/target.lstrip('/')).read_bytes(),before[target])
   else:p.unlink(missing_ok=True)
  if cutover:replace(LEGACY,(cp/'restore-assurance.before.json').read_bytes(),metadata)
  if old_timer:command(['systemctl','enable','--now','daemon-restore-assurance-publisher.timer'])
  if inv_timer:command(['systemctl','start','phoenix-inventory.timer'])
  command(['systemctl','restart','phoenix-api.service']);command(['systemctl','restart','daemon-control-exporter.service']);raise
 finally:guard_lock.close()
def main():
 p=argparse.ArgumentParser();p.add_argument('--bundle',type=pathlib.Path,required=True);a=p.parse_args();print(json.dumps(run(json.loads(a.bundle.read_text()))))
if __name__=='__main__':main()
