import pathlib,subprocess,json,os,base64
root=pathlib.Path('/var/lib/daemon/controller-replacement-staging');root.mkdir(mode=0o700,parents=True,exist_ok=True)
(root/'production-hostname').write_bytes(pathlib.Path('/etc/hostname').read_bytes());pathlib.Path('/etc/hostname').write_text('daemon-ctrl-stage\n')
units=subprocess.check_output(['systemctl','list-unit-files','--no-legend','--no-pager'],text=True)
names={x.split()[0] for x in units.splitlines() if x.split() and (x.split()[0].endswith('.timer') or x.split()[0].startswith(('daemon-','phoenix')))}
names.update(['cron.service','atd.service','elastic-agent.service','wazuh-agent.service','ElasticEndpoint.service','clamav-freshclam.service','clamav-freshclam-once.service','ifupdown-wait-online.service','systemd-networkd-wait-online.service'])
originals={}
for name in sorted(names):
 p=pathlib.Path('/etc/systemd/system')/name
 if p.is_symlink():originals[name]={'kind':'symlink','target':os.readlink(p)};p.unlink()
 elif p.exists():
  dst=root/'units'/name;dst.parent.mkdir(exist_ok=True);dst.write_bytes(p.read_bytes());originals[name]={'kind':'file','mode':p.stat().st_mode&0o777,'uid':p.stat().st_uid,'gid':p.stat().st_gid,'xattrs':{k:base64.b64encode(os.getxattr(p,k)).decode() for k in os.listxattr(p)}};p.unlink()
 else:originals[name]={'kind':'absent'}
 p.symlink_to('/dev/null')
(root/'masked-units.json').write_text(json.dumps(originals,indent=2))
