#!/usr/bin/python3
"""Restore only this component's pinned checkpoint files, preserving reviews."""
import hashlib,json,os,pathlib,shutil,sys,subprocess
cp=pathlib.Path(sys.argv[1]);assert cp.parent==pathlib.Path('/root/daemon-wireless-checkpoints') and cp.is_dir() and not cp.is_symlink() and cp.stat().st_uid==0
v=json.loads((cp/'manifest.json').read_text())
for n,row in v.items():
 p=pathlib.Path(n);assert p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256'],'A later change exists; reconcile instead of overwriting'
for n,row in v.items():
 p=pathlib.Path(n);prior=row['prior']
 if prior:
  tmp=p.with_suffix(p.suffix+'.wireless-rollback');shutil.copyfile(cp/n.lstrip('/'),tmp);tmp.chmod(prior['mode']);os.chown(tmp,prior['uid'],prior['gid']);tmp.replace(p)
 else:p.unlink()
if any(n.startswith('/etc/systemd/') for n in v):
 subprocess.run(['systemctl','daemon-reload'],check=True);subprocess.run(['systemctl','restart','phoenix-api.service'],check=True,timeout=25)
print(json.dumps({'rolled_back':True,'history_and_assessments_retained':True,'network_policy_changed':False}))
