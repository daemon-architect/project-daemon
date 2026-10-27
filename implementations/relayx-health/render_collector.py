#!/usr/bin/env python3
"""Render the collected controller source using private management-role values."""
import argparse,ast,hashlib,ipaddress,json,os,pathlib
ROLES=('ARGUS_MANAGEMENT_ADDRESS','CTRL_MANAGEMENT_ADDRESS','CERBERUS_MANAGEMENT_ADDRESS')
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('values',type=pathlib.Path);p.add_argument('--output',required=True,type=pathlib.Path);a=p.parse_args()
 assert not a.values.is_symlink() and a.values.stat().st_mode & 0o077==0,'Use a protected 0600 values file'
 values=json.loads(a.values.read_text());assert set(values)==set(ROLES)
 private=tuple(ipaddress.ip_network(n) for n in ['10.0.0.0/8','172.16.0.0/12','192.168.0.0/16'])
 for v in values.values():
  address=ipaddress.ip_address(v);assert address.version==4 and any(address in n for n in private),'Management roles must be verified private IPv4 addresses'
 text=(pathlib.Path(__file__).resolve().parent/'defense_health.py.in').read_text()
 for role in ROLES:assert '<'+role+'>' in text;text=text.replace('<'+role+'>',values[role])
 assert not any('<'+r+'>' in text for r in ROLES);ast.parse(text)
 fd=os.open(a.output,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o700)
 with os.fdopen(fd,'w') as stream:stream.write(text);stream.flush();os.fsync(stream.fileno())
 print(json.dumps({'rendered':True,'sha256':hashlib.sha256(text.encode()).hexdigest(),'installed_or_executed':False}))
if __name__=='__main__':main()
