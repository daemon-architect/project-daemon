#!/usr/bin/python3
"""Read-only identity checks; the caller must establish owned-copy isolation first."""
import argparse,hashlib,json,os,pathlib,pwd,subprocess,sys
sys.path.insert(0,'/opt/daemon/phoenix/api')
def public_identity(text):
 fields=text.split()
 if len(fields)<2:raise ValueError('Public identity is incomplete')
 return ' '.join(fields[:2])
def keygen_argv(key,account,effective_uid):
 command=['ssh-keygen','-y','-f',str(key)]
 if effective_uid==0:return ['runuser','-u',account.pw_name,'--']+command
 if effective_uid!=account.pw_uid:raise PermissionError('Use the configured inventory identity')
 return command
def matches_reference(public,expected):
 if expected is None:return None
 if len(expected)!=64 or any(c not in '0123456789abcdef' for c in expected):raise ValueError('Invalid identity reference')
 return hashlib.sha256(public_identity(public).encode()).hexdigest()==expected
def verify(expected=None):
 from inventory_transport import load_config
 c=load_config();key=pathlib.Path(c['identity_file']);public=key.with_name(key.name+'.pub');account=pwd.getpwnam('phoenix-inventory');q=subprocess.run(keygen_argv(key,account,os.geteuid()),check=True,capture_output=True,text=True,timeout=10);same=public_identity(q.stdout)==public_identity(public.read_text());web_denied=all(subprocess.run(['runuser','-u','phoenix-web','--','test','-r',str(p)],capture_output=True).returncode!=0 for p in [key,pathlib.Path('/etc/daemon/phoenix-inventory/transport.json')]);link=pathlib.Path('/opt/daemon/state/phoenix/inventory-current.json');policy=pathlib.Path('/etc/systemd/system/phoenix-inventory.service.d/90-dedicated-reader.conf').read_text()
 return {'transport_configuration_valid':True,'key_pair_matches':same,'dedicated_non_login_identity':account.pw_uid>0 and account.pw_shell.endswith('nologin'),'web_cannot_read_identity':web_denied,'consumer_link_preserved':link.is_symlink() and link.resolve()==pathlib.Path('/var/lib/phoenix-inventory/current.json'),'dedicated_policy_restored':'User=phoenix-inventory' in policy and 'IPAddressDeny=any' in policy,'public_identity_matches_current':matches_reference(public.read_text(),expected),'key_material_returned':False}
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--expected-public-identity-sha256-file',type=pathlib.Path);args=parser.parse_args();expected=None
 if args.expected_public_identity_sha256_file:
  p=args.expected_public_identity_sha256_file;st=p.lstat()
  if p.is_symlink() or st.st_uid!=0 or st.st_mode&0o077:raise ValueError('Identity reference must be root-only')
  expected=p.read_text().strip()
 print(json.dumps(verify(expected)))
if __name__=='__main__':
 try:main()
 except Exception as e:print(json.dumps({'passed':False,'error_type':type(e).__name__,'key_material_returned':False}));raise SystemExit(1)
