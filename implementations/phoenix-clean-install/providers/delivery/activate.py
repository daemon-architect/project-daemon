#!/usr/bin/python3
"""Activate only an untouched unconfigured provider using reviewed protected inputs."""
import argparse,hashlib,json,os,pathlib
import install as kit
import delivery_assurance as d

def main():
 p=argparse.ArgumentParser();p.add_argument('--site',type=pathlib.Path,required=True);a=p.parse_args()
 if os.geteuid()!=0:raise PermissionError('Root required')
 for row in kit.payload():
  target=d.protected(row['destination'],1048576)
  if hashlib.sha256(target.read_bytes()).hexdigest()!=row['sha256']:raise ValueError('Installed source drift')
 if kit.CONFIG.exists() or kit.CONFIG.is_symlink() or kit.POLICY.read_text()!=kit.DENY:raise ValueError('Configured provider requires reviewed upgrade')
 old=(kit.STATE/'current.json').read_bytes();value=json.loads(old)
 if value.get('available') is not False or value.get('state')!='unconfigured' or value.get('observed_at') is not None:raise ValueError('Unexpected prior observation')
 cfg=d.load_config(a.site);raw=(json.dumps(cfg,indent=2)+'\n').encode();kit.put(kit.CONFIG,raw,0o600)
 try:
  kit.put(kit.POLICY,d.policy(cfg).encode(),0o644);kit.run('systemctl','daemon-reload');kit.run('systemctl','start',kit.UNIT.name);current=json.loads((kit.STATE/'current.json').read_text())
  if current.get('available') is not True or {x['name'] for x in current.get('hosts',[])}!={x['name'] for x in cfg['targets']}:raise ValueError('Configured collection failed')
 except Exception:
  if kit.CONFIG.read_bytes()!=raw:raise RuntimeError('Concurrent configuration change; stop for review') from None
  kit.CONFIG.unlink();kit.put(kit.POLICY,kit.DENY.encode(),0o644);st=(kit.STATE/'current.json').stat();kit.put(kit.STATE/'current.json',old,st.st_mode&0o777,st.st_uid,st.st_gid);kit.run('systemctl','daemon-reload');raise
 print(json.dumps({'configured':True,'peer_count':len(d.peers(cfg)),'target_count':len(cfg['targets']),'actual_delivery_accepted':False,'root_authority':'existing_administrative_ssh_identity','keys_created_or_authorized':False}))
if __name__=='__main__':main()
