#!/usr/bin/python3
"""Activate an already staged, reviewed single-node Salt ownership overlay.

Accepts reviewed source bytes through stdin. Never publishes native state data.
Restart scope is salt-master only; any failed acceptance restores its prior roots.
"""
import pathlib,json,sys,subprocess,hashlib,os,tempfile,time,posixpath,re
v=json.load(sys.stdin)
base=pathlib.Path('/var/lib/daemon/argus-native-reconcile-20261028');base.mkdir(mode=0o700,parents=True,exist_ok=True)
receipt=base/'activation-progress.json';stage='preflight';changed=False
fragment=pathlib.Path('/etc/salt/master.d/91-daemon-system-ownership-roots.conf')
profile_path=pathlib.Path('/var/lib/daemon/system-ownership/profile.json')
overlay=pathlib.Path('/usr/local/lib/daemon/salt-state-overlays')
header='#!daemon_vendor_source|jinja|yaml|daemon_system_ownership\n# Read current authoritative state; apply administrative ownership policy.\n'
def write(p,s,mode=0o600):
 p.parent.mkdir(parents=True,exist_ok=True,mode=0o700);fd,n=tempfile.mkstemp(prefix='.'+p.name+'.',dir=p.parent)
 with os.fdopen(fd,'w') as f:os.fchmod(f.fileno(),mode);f.write(s);f.flush();os.fsync(f.fileno())
 os.replace(n,p)
def progress(state,**kw):write(receipt,json.dumps({'stage':state,'observed_at':time.time(),**kw})+'\n')
def run(a,timeout=20):return subprocess.check_output(a,text=True,stderr=subprocess.PIPE,timeout=timeout).strip()
def native(code):return json.loads(run(['/opt/saltstack/salt/bin/python3.10','-c',code]))
def config():return native("import salt.config,json;d=salt.config.master_config('/etc/salt/master');print(json.dumps({'file_roots':d['file_roots'],'renderer':d['renderer']}))")
def ping():
 try:p=subprocess.run(['salt','--static','--no-color','--log-level=quiet','--timeout=5','--out=json','argus-01_standalone','test.ping'],capture_output=True,text=True,timeout=25)
 except subprocess.TimeoutExpired:return False
 try:return p.returncode==0 and json.loads(p.stdout).get('argus-01_standalone') is True
 except ValueError:return False
containers=['so-suricata','so-zeek','so-elasticsearch','so-logstash','so-soc']
def starts():return run(['docker','inspect','--format','{{.Name}} {{.State.StartedAt}}',*containers])
try:
 progress(stage)
 assert not pathlib.Path('/etc/salt/master.d/90-daemon-system-ownership.conf').exists()
 assert not fragment.exists() and not profile_path.exists(),'An existing activated policy requires an explicit upgrade procedure'
 for name in ['daemon_vendor_source.py','daemon_system_ownership.py']:
  p=pathlib.Path('/usr/local/lib/daemon/salt-renderers')/name
  assert p.is_file() and p.stat().st_uid==0 and not p.stat().st_mode&0o022
  assert hashlib.sha256(p.read_bytes()).hexdigest()==hashlib.sha256(v[name].encode()).hexdigest(),'Staged source mismatch'
 before=config();assert before['renderer']=='jinja|yaml'
 assert before['file_roots']['base'][:2]==['/opt/so/saltstack/local/salt','/opt/so/saltstack/default/salt']
 keys=json.loads(run(['salt-key','--out=json','--list=acc']));assert keys.get('minions')==['argus-01_standalone']
 assert ping(),'Native control must respond before configuration change'
 low=json.loads((base/'compiled-lowstate-private.json').read_text())
 names=sorted({x['__sls__'] for x in low if x.get('state')=='file' and x.get('fun') in ['recurse','managed','directory'] and isinstance(x.get('name'),str) and (posixpath.normpath(x['name'])=='/usr/sbin' or posixpath.normpath(x['name']).startswith('/usr/sbin/'))})
 assert 1<=len(names)<=64
 for name in names:
  assert re.fullmatch(r'[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*',name)
  assert (overlay/pathlib.Path(*name.split('.')).with_suffix('.sls')).read_text()==header
 previous_starts=starts();expected={k:list(paths) for k,paths in before['file_roots'].items()};expected['base']=[str(overlay)]+expected['base']
 cp=pathlib.Path('/var/backups/daemon')/('salt-ownership-activation-'+str(time.time_ns()));cp.mkdir(mode=0o700,parents=True)
 write(cp/'prior-effective-config.json',json.dumps(before))
 stage='activate_roots';progress(stage);write(fragment,json.dumps({'file_roots':expected},indent=2)+'\n');changed=True
 parsed=config();assert parsed['renderer']=='jinja|yaml' and parsed['file_roots']==expected
 stage='restart_native_control';progress(stage)
 subprocess.run(['systemctl','restart','salt-master.service'],capture_output=True,check=True,timeout=330)
 stage='native_acceptance';progress(stage);deadline=time.monotonic()+120
 while not ping():
  if time.monotonic()>deadline:raise RuntimeError('Native control acceptance deadline')
  time.sleep(3)
 assert starts()==previous_starts,'Inspection-container lifecycle changed'
 profile={'schema':'daemon.argus-system-ownership.v1','namespaces':names,'origin_roots':before['file_roots']['base'][:2],'original_file_roots':before['file_roots'],'overlay_root':str(overlay),'wrapper_header':header,'expected_master_roots':expected,'master_renderer':'jinja|yaml','runtime_renderer_directory':'/usr/local/lib/daemon/salt-renderers','code_sha256':{k:hashlib.sha256(v[k].encode()).hexdigest() for k in ['daemon_vendor_source.py','daemon_system_ownership.py']}}
 write(profile_path,json.dumps(profile,indent=2)+'\n');progress('accepted',namespace_count=len(names),native_ping=True,inspection_containers_unchanged=True,checkpoint=str(cp));print(receipt.read_text())
except Exception as e:
 if changed:
  fragment.unlink(missing_ok=True);profile_path.unlink(missing_ok=True)
  subprocess.run(['systemctl','reset-failed','salt-master.service'],capture_output=True,timeout=10)
  subprocess.run(['systemctl','restart','--no-block','salt-master.service'],capture_output=True,timeout=10)
 progress('failed',failed_stage=stage,error_class=type(e).__name__,configuration_rolled_back=changed)
 print(receipt.read_text());sys.exit(1)
