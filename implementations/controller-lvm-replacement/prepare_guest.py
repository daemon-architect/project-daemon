import pathlib,subprocess,json,os
root=pathlib.Path('/var/lib/daemon/controller-replacement-staging');root.mkdir(mode=0o700,parents=True,exist_ok=True)
# Save exact originals inside the offline guest; never export identity or secrets.
for path in ['/etc/fstab','/etc/hostname','/etc/hosts','/etc/machine-id']:
 p=pathlib.Path(path)
 if p.exists():(root/p.name).write_bytes(p.read_bytes())
lines=pathlib.Path('/etc/fstab').read_text().splitlines();lines=[x for x in lines if not x.strip() or x.lstrip().startswith('#') or len(x.split())<3 or x.split()[2]!='swap']
lines.append('/swapfile none swap sw 0 0');pathlib.Path('/etc/fstab').write_text('\n'.join(lines)+'\n')
if not pathlib.Path('/swapfile').exists():
 subprocess.run(['fallocate','-l','2G','/swapfile'],check=True);pathlib.Path('/swapfile').chmod(0o600);subprocess.run(['mkswap','/swapfile'],check=True,stdout=subprocess.DEVNULL)
pathlib.Path('/etc/hostname').write_text('daemon-ctrl-stage\n')
# A disconnected first boot must not run copied operations, enrollment or scheduled jobs.
units=subprocess.check_output(['systemctl','list-unit-files','--no-legend','--no-pager'],text=True)
names={x.split()[0] for x in units.splitlines() if x.split() and (x.split()[0].endswith('.timer') or x.split()[0].startswith(('daemon-','phoenix')))}
names.update(['cron.service','atd.service','elastic-agent.service','wazuh-agent.service'])
originals={}
for name in sorted(names):
 p=pathlib.Path('/etc/systemd/system')/name
 if p.is_symlink():originals[name]={'kind':'symlink','target':os.readlink(p)};p.unlink()
 elif p.exists():
  dst=root/'units'/name;dst.parent.mkdir(exist_ok=True);dst.write_bytes(p.read_bytes());originals[name]={'kind':'file','mode':p.stat().st_mode&0o777};p.unlink()
 else:originals[name]={'kind':'absent'}
 p.symlink_to('/dev/null')
(root/'masked-units.json').write_text(json.dumps(originals,indent=2))
# Install LVM initramfs support without permitting chroot package scripts to start services.
p=pathlib.Path('/usr/sbin/policy-rc.d');(root/'policy-rc.d.original').write_bytes(p.read_bytes()) if p.exists() else None
p.write_text('#!/bin/sh\nexit 101\n');p.chmod(0o755)
(root/'prepared.json').write_text(json.dumps({'automation_masked':len(names),'network_must_remain_disconnected':True,'production_identity_not_activated':True}))
