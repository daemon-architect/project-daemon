#!/usr/bin/python3
"""Install the reviewed guard only after native ownership acceptance."""
import pathlib,json,os,tempfile,subprocess
B=pathlib.Path(__file__).resolve().parent
assert os.geteuid()==0
p=pathlib.Path('/var/lib/daemon/argus-native-reconcile-20261028/reconcile-progress.json');r=json.loads(p.read_text());assert r.get('stage')=='accepted' and r.get('content_modes_types_paths_unchanged')
assert pathlib.Path('/var/lib/daemon/system-ownership/profile.json').is_file()
assert all(p.lstat().st_uid==0 and p.lstat().st_gid==0 for p in pathlib.Path('/usr/sbin').rglob('*')),'Review unexpected child metadata before enabling the guard'
for name in ['ownership_guard.py','daemon-argus-ownership-check.service','daemon-argus-ownership-check.timer']:
 p=pathlib.Path('/usr/local/sbin/daemon-argus-ownership-check.py') if name.endswith('.py') else pathlib.Path('/etc/systemd/system')/name
 assert not p.exists(),'An installed guard needs an explicit reviewed upgrade'
 source=(B/name).read_text()
 if name.endswith('.py'):compile(source,str(p),'exec')
 fd,n=tempfile.mkstemp(dir=p.parent)
 with os.fdopen(fd,'w') as f:os.fchmod(f.fileno(),0o750 if name.endswith('.py') else 0o644);f.write(source);f.flush();os.fsync(f.fileno())
 os.replace(n,p)
subprocess.run(['systemd-analyze','verify','/etc/systemd/system/daemon-argus-ownership-check.service','/etc/systemd/system/daemon-argus-ownership-check.timer'],check=True)
subprocess.run(['systemctl','daemon-reload'],check=True)
subprocess.run(['systemctl','start','daemon-argus-ownership-check.service'],check=True)
subprocess.run(['systemctl','enable','--now','daemon-argus-ownership-check.timer'],check=True)
print('Argus ownership guard installed; verify its dated native receipt')
