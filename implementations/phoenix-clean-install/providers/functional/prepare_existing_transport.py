#!/usr/bin/python3
"""Build explicit transport from existing approved media registration, never key values."""
import argparse,json,os,pathlib,tempfile
from functional_transport import load_config,protected_file
from policy import validate

def main():
 p=argparse.ArgumentParser();p.add_argument('--identity-file',required=True);p.add_argument('--known-hosts-file',required=True);p.add_argument('--resolver',action='append',required=True);p.add_argument('--output',type=pathlib.Path,required=True);a=p.parse_args();assert os.geteuid()==0;cfg=json.loads(protected_file('/etc/daemon/functional-assurance.json',65536,True).read_text());registered=json.loads(protected_file('/etc/daemon/autonomy-targets.json',256*1024,True).read_text());targets=[]
 for expected in cfg['media_targets']:
  peer=next(x for x in registered if x['name']==expected['name'])
  if peer.get('guest_id') or peer.get('forced_probe'):raise ValueError('This entry point supports only the existing direct SSH media cohort')
  targets.append({**expected,'address':peer['address']})
 transport={'schema':'daemon.phoenix.functional-transport.v1','identity_file':a.identity_file,'known_hosts_file':a.known_hosts_file,'targets':targets};peers=validate(cfg,transport,a.resolver)
 with tempfile.TemporaryDirectory(prefix='functional-explicit-inputs-') as directory:
  path=pathlib.Path(directory)/'transport.json';path.write_text(json.dumps(transport));path.chmod(0o600);load_config(path)
 fd=os.open(a.output,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump({'transport':transport,'resolvers':a.resolver},f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({'prepared':True,'roles':len(targets),'peers':len(peers),'key_values_copied':False,'ssh_authorization_changed':False}))
if __name__=='__main__':main()
