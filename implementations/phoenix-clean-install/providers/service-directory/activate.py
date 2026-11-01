#!/usr/bin/python3
"""Activate only the exact staged catalog provider; no network configuration edits."""
import argparse,grp,json,os,pathlib,subprocess,time
from catalog_policy import peers,egress
B=pathlib.Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--catalog',required=True,type=pathlib.Path);p.add_argument('--resolver',action='append',required=True);a=p.parse_args();assert os.geteuid()==0;st=a.catalog.lstat();assert not a.catalog.is_symlink() and st.st_uid==0 and not st.st_mode&0o077 and st.st_size<256*1024;data=json.loads(a.catalog.read_text());allowed=peers(data,a.resolver);policy=pathlib.Path('/etc/systemd/system/daemon-service-directory.service.d/90-configured-peers.conf');catalog=pathlib.Path('/etc/daemon/phoenix/services-catalog.json');assert policy.read_text()==egress([]) and policy.stat().st_uid==0 and not policy.is_symlink();assert not catalog.exists() and not catalog.is_symlink();unit=policy.parent.parent/'daemon-service-directory.service';assert unit.read_bytes()==(B/unit.name).read_bytes();catalog.parent.mkdir(parents=True,exist_ok=True,mode=0o750);catalog.parent.chmod(0o750);os.chown(catalog.parent,0,grp.getgrnam('phoenix-web').gr_gid);catalog.write_text(json.dumps(data,indent=2)+'\n');catalog.chmod(0o640);os.chown(catalog,0,grp.getgrnam('phoenix-web').gr_gid)
 def put(body):
  q=policy.with_suffix('.activation-pending');assert not q.exists();q.write_text(body);q.chmod(0o644);q.replace(policy)
 try:
  put(egress(allowed));subprocess.run(['systemctl','daemon-reload'],check=True,capture_output=True,timeout=20);subprocess.run(['systemctl','start','daemon-service-directory.service'],check=True,capture_output=True,timeout=65);out=json.loads(pathlib.Path('/var/lib/phoenix-directory/current.json').read_text());assert out['available'] and len(out['services'])==len(data['services'])
 except Exception:
  put(egress([]));subprocess.run(['systemctl','daemon-reload'],capture_output=True,check=True,timeout=20);catalog.rename(catalog.with_name('services-catalog.activation-failed-'+str(time.time_ns())+'.json'));raise
 print(json.dumps({'activated':True,'service_count':len(data['services']),'configured_peers':len(allowed),'operational_authority_added':False,'application_health_not_inferred_from_tcp':True}))
if __name__=='__main__':main()
