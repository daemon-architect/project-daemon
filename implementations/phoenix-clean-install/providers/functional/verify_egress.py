#!/usr/bin/python3
"""Verify native non-peer egress denial with reachable before/after controls."""
import argparse,json,os,pathlib,socket,subprocess,time
import install as kit
from functional_transport import load_config,private_address
from policy import validate,dropin

def reachable(address):
 try:
  with socket.create_connection((address,22),timeout=2):return True
 except OSError:return False

def verify(address):
 assert os.geteuid()==0;address=private_address(address);cfg=json.loads(kit.CONFIG.read_text());transport=load_config();resolvers=[s.split()[1] for s in pathlib.Path('/etc/resolv.conf').read_text().splitlines() if s.startswith('nameserver ')];peers=validate(cfg,transport,resolvers);assert address not in peers,'Control must be outside the explicit peer set';assert kit.POLICY.read_text()==dropin(peers);before=reachable(address);assert before,'Non-peer control is not reachable before the test'
 script="import socket,json\ntry:\n s=socket.create_connection(("+repr(address)+",22),timeout=2);s.close();r=True\nexcept OSError:r=False\nprint(json.dumps({'reachable':r}))"
 args=['systemd-run','--quiet','--wait','--pipe','--collect','--unit=daemon-functional-egress-'+str(time.time_ns()),'--property=User=root','--property=Group=phoenix-web','--property=CapabilityBoundingSet=','--property=NoNewPrivileges=yes','--property=TimeoutStartSec=10','--property=IPAddressDeny=any',*['--property=IPAddressAllow='+p+'/32' for p in peers],'/usr/bin/python3','-c',script];q=subprocess.run(args,capture_output=True,text=True,check=True,timeout=20);blocked=json.loads(q.stdout)['reachable'] is False;after=reachable(address);assert blocked and after,'Native peer isolation negative control failed'
 return {'observed_at':time.time(),'passed':True,'nonpeer_reachable_before':before,'nonpeer_denied_under_native_policy':blocked,'nonpeer_reachable_after':after,'explicit_peers':len(peers),'ssh_authentication_attempted':False,'transient_job_collected':True,'application_or_network_configuration_changed':False,'scope':'Native policy negative control with TCP handshake only; not a packet trace or remote server authorization test.'}

def main():
 p=argparse.ArgumentParser();p.add_argument('--nonpeer-address',required=True);a=p.parse_args();print(json.dumps(verify(a.nonpeer_address)))
if __name__=='__main__':main()
