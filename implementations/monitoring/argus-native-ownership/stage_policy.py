#!/usr/bin/python3
"""Stage ownership adapters on an already provisioned, accepted SO standalone.

This installer creates inert source/wrappers and a minion renderer fragment. It
never restarts services or executes highstate. Activate only after native checks.
"""
import pathlib,json,os,sys,tempfile,posixpath,re,time,subprocess,shutil
B=pathlib.Path(__file__).resolve().parent
TARGET=pathlib.Path('/var/lib/daemon/argus-native-reconcile-20261028')
if os.geteuid()!=0:raise SystemExit('Run as root on the standalone SO host')
assert not pathlib.Path('/var/lib/daemon/system-ownership/profile.json').exists(),'Use an explicit reviewed upgrade for an existing policy'
low=json.loads((TARGET/'compiled-lowstate-private.json').read_text())
assert isinstance(low,list) and len(low)>100 and all(isinstance(x,dict) for x in low),'Incomplete or failed native compilation'
names=sorted({x['__sls__'] for x in low if x.get('state')=='file' and x.get('fun') in ['recurse','managed','directory'] and isinstance(x.get('name'),str) and (posixpath.normpath(x['name'])=='/usr/sbin' or posixpath.normpath(x['name']).startswith('/usr/sbin/'))})
assert 1<=len(names)<=64
for name in names:assert re.fullmatch(r'[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*',name)
renderer=pathlib.Path('/usr/local/lib/daemon/salt-renderers');overlay=pathlib.Path('/usr/local/lib/daemon/salt-state-overlays');fragment=pathlib.Path('/etc/salt/minion.d/90-daemon-system-ownership.conf')
assert not renderer.exists() and not overlay.exists() and not fragment.exists(),'Refuse to overwrite a previous installation'
assert not pathlib.Path('/etc/salt/master.d/90-daemon-system-ownership.conf').exists()
cp=pathlib.Path('/var/backups/daemon')/('salt-ownership-stage-'+str(time.time_ns()));cp.mkdir(mode=0o700,parents=True)
def write(p,s,mode):
 p.parent.mkdir(parents=True,exist_ok=True,mode=0o750);fd,n=tempfile.mkstemp(dir=p.parent)
 with os.fdopen(fd,'w') as f:os.fchmod(f.fileno(),mode);f.write(s);f.flush();os.fsync(f.fileno())
 os.replace(n,p)
for name in ['daemon_vendor_source.py','daemon_system_ownership.py']:
 source=(B/name).read_text();compile(source,str(renderer/name),'exec');write(renderer/name,source,0o750)
header='#!daemon_vendor_source|jinja|yaml|daemon_system_ownership\n# Read current authoritative state; apply administrative ownership policy.\n'
for name in names:write((overlay/pathlib.Path(*name.split('.'))).with_suffix('.sls'),header,0o640)
write(fragment,'render_dirs:\n  - /usr/local/lib/daemon/salt-renderers\nrenderer: jinja|yaml|daemon_system_ownership\n',0o600)
write(cp/'scope.json',json.dumps({'created_renderer':str(renderer),'created_overlay':str(overlay),'created_minion_fragment':str(fragment),'native_execution':False}),0o600)
print(json.dumps({'staged':True,'native_execution':False,'namespace_count':len(names),'checkpoint':str(cp)}))
