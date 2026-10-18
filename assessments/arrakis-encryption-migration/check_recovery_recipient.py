"""Check existing CMS recipient protections and a synthetic in-memory round trip."""
import sys,json
from pathlib import Path
sys.path.insert(0,'/home/operator/daemon-ops');import tls_logging as t
r=t.host('ctrl',r'''import subprocess,pathlib,stat,json,os,time
p=pathlib.Path('/opt/daemon/secrets/infrastructure/arrakis-config-backup');cert=p/'recipient.crt';key=p/'recipient.key'
s=key.stat();assert s.st_uid==0 and stat.S_IMODE(s.st_mode)==0o600
assert stat.S_IMODE(p.stat().st_mode)&0o077==0
def run(args,data=None):
 r=subprocess.run(args,input=data,capture_output=True,timeout=20);assert r.returncode==0,'Recovery recipient check failed';return r.stdout
public_cert=run(['openssl','x509','-in',str(cert),'-pubkey','-noout'])
public_key=run(['openssl','pkey','-in',str(key),'-pubout']);assert public_cert==public_key
valid=subprocess.run(['openssl','x509','-in',str(cert),'-noout','-checkend',str(30*86400)],capture_output=True).returncode==0
payload=os.urandom(32)
envelope=run(['openssl','cms','-encrypt','-binary','-outform','DER','-aes-256-cbc',str(cert)],payload)
recovered=run(['openssl','cms','-decrypt','-binary','-inform','DER','-inkey',str(key),'-recip',str(cert)],envelope);assert recovered==payload
print(json.dumps({'observed_at':time.time(),'private_key_root_owned':True,'private_key_mode':'0600','directory_private':True,'certificate_matches_private_key':True,'certificate_valid_next_30_days':valid,'synthetic_cms_round_trip':True,'production_key_created':False,'secrets_exported':False,'limits':'Existing recipient verified; a new production Arrakis dataset key still requires generation, escrow, native validation and recovery acceptance.'}))
''',timeout=65)
Path(__file__).with_name('recovery-recipient-preflight.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
