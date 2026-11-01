#!/usr/bin/python3
"""Fresh read-only service provider; existing units and outputs are refused."""
import argparse,grp,hashlib,json,os,pathlib,pwd,shutil,subprocess
from catalog_policy import peers,egress
B=pathlib.Path(__file__).resolve().parent

def run(*args,timeout=65):return subprocess.run(args,check=True,capture_output=True,text=True,timeout=timeout)
def main():
 p=argparse.ArgumentParser();p.add_argument('--unconfigured',action='store_true');p.add_argument('--catalog',type=pathlib.Path);p.add_argument('--resolver',action='append',default=[]);a=p.parse_args();assert os.geteuid()==0 and a.unconfigured != bool(a.catalog),'Select a catalog or explicit unconfigured staging'
 assert 'PHOENIX_DEPLOYMENT_MODE=read_only' in pathlib.Path('/opt/daemon/phoenix/phoenix-api.env').read_text().splitlines();gid=grp.getgrnam('phoenix-web').gr_gid
 unit=pathlib.Path('/etc/systemd/system/daemon-service-directory.service');timer=unit.with_suffix('.timer');policy=unit.parent/'daemon-service-directory.service.d/90-configured-peers.conf';source=pathlib.Path('/usr/local/sbin/daemon-service-directory');catalog=pathlib.Path('/etc/daemon/phoenix/services-catalog.json');legacy=pathlib.Path('/opt/daemon/state/phoenix/services-current.json');state=pathlib.Path('/var/lib/phoenix-directory')
 assert not any(p.exists() or p.is_symlink() for p in [unit,timer,policy,source,catalog,legacy,state]),'Fresh provider only; existing state refused'
 try:pwd.getpwnam('phoenix-directory');raise AssertionError('Unexpected existing provider identity')
 except KeyError:pass

 if a.catalog:
  st=a.catalog.lstat();assert not a.catalog.is_symlink() and st.st_uid==0 and not st.st_mode&0o077 and st.st_size<256*1024,'Protected root-only catalog input required'
 configured=json.loads(a.catalog.read_text()) if a.catalog else None;allowed=peers(configured,a.resolver) if configured else [];row=json.loads((B/'SOURCE-PROVENANCE.json').read_text())['files'][0];raw=(B/'daemon-service-directory').read_bytes();assert hashlib.sha256(raw).hexdigest()==row['sha256'];compile(raw,str(source),'exec')
 run('useradd','--system','--no-create-home','--home-dir','/nonexistent','--shell','/usr/sbin/nologin','--gid','phoenix-web','phoenix-directory');uid=pwd.getpwnam('phoenix-directory').pw_uid;source.parent.mkdir(parents=True,exist_ok=True);source.write_bytes(raw);source.chmod(0o644);os.chown(source,0,0);state.mkdir(mode=0o750);os.chown(state,uid,gid);out=state/'current.json';out.write_text(json.dumps({'available':False,'services':[],'reason':'Configured provider has not yet produced an observation.'})+'\n');out.chmod(0o640);os.chown(out,uid,gid)
 if configured:
  catalog.parent.mkdir(parents=True,exist_ok=True,mode=0o750);catalog.parent.chmod(0o750);os.chown(catalog.parent,0,gid);catalog.write_text(json.dumps(configured,indent=2)+'\n');catalog.chmod(0o640);os.chown(catalog,0,gid)
 for dst in [unit,timer]:shutil.copyfile(B/dst.name,dst);dst.chmod(0o644);os.chown(dst,0,0)
 policy.parent.mkdir(mode=0o755,exist_ok=True);policy.write_text(egress(allowed));policy.chmod(0o644);legacy.symlink_to(out);run('systemd-analyze','verify',str(unit),str(timer));run('systemctl','daemon-reload');run('systemctl','start',unit.name);run('systemctl','enable','--now',timer.name)
 if configured:
  d=json.loads(out.read_text());assert d['available'] and len(d['services'])==len(configured['services'])
 print(json.dumps({'installed':True,'configured':bool(configured),'identity':'phoenix-directory','source_files':1,'operational_authority_added':False,'consumer_path_preserved':True,'configured_peers':len(allowed)}))
if __name__=='__main__':main()
