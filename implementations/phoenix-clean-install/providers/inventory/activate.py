#!/usr/bin/python3
"""Add only the configured peer to a previously denied, unconfigured provider."""
import json,os,pathlib,subprocess,sys,time
B=pathlib.Path(__file__).resolve().parent;sys.path[:0]=[str(B),'/opt/daemon/phoenix/api']
from inventory_transport import load_config
from service_policy import dropin

def main():
 assert os.geteuid()==0;cfg=load_config();p=pathlib.Path('/etc/systemd/system/phoenix-inventory.service.d/90-dedicated-reader.conf');assert not p.is_symlink() and p.stat().st_uid==0 and p.read_text()==dropin(),'Only the untouched unconfigured policy can be activated'
 unit=pathlib.Path('/etc/systemd/system/phoenix-inventory.service');assert unit.read_bytes()==(B/'phoenix-inventory.service').read_bytes(),'Existing service differs from the reviewed template'
 checkpoint=pathlib.Path('/var/backups/daemon')/('inventory-activation-'+str(time.time_ns()));checkpoint.mkdir(parents=True,mode=0o700);(checkpoint/'policy.before.conf').write_text(p.read_text());(checkpoint/'policy.before.conf').chmod(0o600)
 def put(body):
  q=p.with_suffix('.activation-pending');assert not q.exists();q.write_text(body);q.chmod(0o644);q.replace(p)
 try:
  put(dropin(cfg['host']));subprocess.run(['systemctl','daemon-reload'],check=True,capture_output=True,timeout=20);subprocess.run(['systemctl','start','phoenix-inventory.service'],check=True,capture_output=True,timeout=65);d=json.loads(pathlib.Path('/var/lib/phoenix-inventory/current.json').read_text());assert d.get('status')=='current' and d.get('transport_contract')==1 and not d.get('error')
 except Exception:
  put(dropin());subprocess.run(['systemctl','daemon-reload'],check=True,capture_output=True,timeout=20);raise
 print(json.dumps({'activated':True,'identity':'phoenix-inventory','current':True,'guest_count':len(d['guests']),'peer_only_egress':True,'operational_authority_added':False}))
if __name__=='__main__':main()
