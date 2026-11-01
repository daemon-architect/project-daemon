#!/usr/bin/python3
"""Install the source/UI on a fresh Debian controller. Existing deployments refused."""
import argparse,grp,hashlib,json,os,pathlib,pwd,secrets,shutil,subprocess
def command(*args):subprocess.run(args,check=True,capture_output=True,timeout=40)
def main():
 p=argparse.ArgumentParser();p.add_argument('--payload',required=True,type=pathlib.Path);p.add_argument('--settings',required=True,type=pathlib.Path);a=p.parse_args();assert os.geteuid()==0
 cfg=json.loads(a.settings.read_text());assert cfg['mode']=='read_only','Operational broker provisioning requires separate acceptance'
 root=pathlib.Path('/opt/daemon');unit=pathlib.Path('/etc/systemd/system/phoenix-api.service');assert not (root/'phoenix/api/server.py').exists() and not unit.exists(),'Fresh install only; existing instance refused'
 command('python3','-c','import yaml; import sys; assert sys.version_info >= (3,13)')
 assert (a.payload/'opt/daemon/phoenix/api/server.py').is_file();assert (a.payload/'opt/daemon/phoenix-tools/core.py').is_file()
 try:
  account=pwd.getpwnam('phoenix-web');assert 0<account.pw_uid<1000 and account.pw_shell in ['/usr/sbin/nologin','/sbin/nologin','/bin/false'],'Existing service identity is unsuitable'
 except KeyError:command('useradd','--system','--user-group','--home-dir','/nonexistent','--shell','/usr/sbin/nologin','phoenix-web')
 gid=grp.getgrnam('phoenix-web').gr_gid
 for name in ['phoenix/api','phoenix/web','phoenix-next/web','phoenix-tools','state/phoenix','state/phoenix/cache']:(root/name).mkdir(parents=True,exist_ok=True,mode=0o755)
 for src in a.payload.rglob('*'):
  if not src.is_file():continue
  assert not src.is_symlink();relative=src.relative_to(a.payload);assert relative.parts[0:2]==('opt','daemon');target=pathlib.Path('/')/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,target);target.chmod(0o644);os.chown(target,0,0)
 password_path=pathlib.Path(cfg['password_file']);st=password_path.lstat();assert password_path.is_file() and not password_path.is_symlink() and st.st_uid==0 and not st.st_mode&0o077 and st.st_size<=4096
 password=password_path.read_text().rstrip('\n');assert len(password)>=8;salt=secrets.token_bytes(16)
 auth=root/'phoenix/auth.json';auth.write_text(json.dumps({'salt':salt.hex(),'password_hash':hashlib.pbkdf2_hmac('sha256',password.encode(),salt,310000).hex(),'session_key':secrets.token_hex(32)}));auth.chmod(0o640);os.chown(auth,0,gid);del password
 pki=pathlib.Path('/etc/daemon/pki/phoenix');pki.mkdir(parents=True,exist_ok=True,mode=0o750);os.chown(pki,0,gid)
 for key,name in [('certificate','tls.crt'),('private_key','tls.key'),('root_ca','root-ca.crt')]:
  dst=pki/name;shutil.copyfile(cfg[key],dst);dst.chmod(0o640);os.chown(dst,0,gid)
 host=cfg.get('bind_address','127.0.0.1');port=cfg.get('port',9400);allowed=cfg['allowed_hosts'];assert isinstance(host,str) and '\n' not in host and type(port) is int and 1024<=port<=65535 and allowed and all(isinstance(x,str) and all(c.isalnum() or c in '.-' for c in x) for x in allowed)
 env=root/'phoenix/phoenix-api.env';env.write_text('PHOENIX_API_HOST='+host+'\nPHOENIX_API_PORT='+str(port)+'\nPHOENIX_UI_PATH=/opt/daemon/phoenix-next/web/index.html\nPHOENIX_DEPLOYMENT_MODE=read_only\nPHOENIX_ALLOWED_HOSTS='+','.join(allowed)+'\n');env.chmod(0o640);os.chown(env,0,gid)
 unit.write_text('''[Unit]
Description=Phoenix command centre API and UI
After=network.target
[Service]
Type=simple
User=phoenix-web
Group=phoenix-web
EnvironmentFile=/opt/daemon/phoenix/phoenix-api.env
Environment=PYTHONDONTWRITEBYTECODE=1
ExecStart=/usr/bin/python3 /opt/daemon/phoenix/api/server.py
Restart=on-failure
RestartSec=5s
TimeoutStopSec=30s
UMask=0027
NoNewPrivileges=yes
CapabilityBoundingSet=
PrivateTmp=yes
ProtectSystem=strict
ProtectHome=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectControlGroups=yes
RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6
MemoryMax=512M
[Install]
WantedBy=multi-user.target
''');unit.chmod(0o644)
 command('systemd-analyze','verify',str(unit));command('systemctl','daemon-reload');command('systemctl','enable','--now','phoenix-api.service')
 print(json.dumps({'installed':True,'identity':'phoenix-web','mode':'read_only','providers_configured':False,'operational_brokers_provisioned':False,'source_files':sum(1 for f in a.payload.rglob('*') if f.is_file())}))
if __name__=='__main__':main()
