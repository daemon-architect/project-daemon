#!/usr/bin/python3
"""Install isolated loopback transports; leave the web API in read-only mode."""
import argparse,grp,json,os,pathlib,pwd,re,secrets,subprocess
def command(*a):subprocess.run(a,check=True,capture_output=True,timeout=30)
def main():
 p=argparse.ArgumentParser();p.add_argument('--empty-provider-map',action='store_true',required=True);a=p.parse_args();assert os.geteuid()==0
 base=pathlib.Path('/opt/daemon/phoenix');env=(base/'phoenix-api.env').read_text();assert 'PHOENIX_DEPLOYMENT_MODE=read_only\n' in env
 for name in ['phoenix-console.service','phoenix-terminal.service','phoenix-staging.service','phoenix-staging.socket']:assert not pathlib.Path('/etc/systemd/system',name).exists(),'Fresh broker install only'
 command('python3','-c','import aiohttp; assert aiohttp.__version__')
 for name in ['console_gateway.py','terminal_broker.py','broker_auth.py']:assert (base/'execution'/name).is_file()
 gid=grp.getgrnam('phoenix-web').gr_gid;assert gid>0 and pwd.getpwnam('phoenix-web').pw_uid>0
 auth=base/'broker-auth';assert not auth.exists();auth.mkdir(mode=0o750);os.chown(auth,0,gid)
 for name in ['console','terminal']:
  token=auth/(name+'.token');token.write_text(secrets.token_hex(32)+'\n');token.chmod(0o640);os.chown(token,0,gid)
 mapping=pathlib.Path('/etc/daemon/phoenix-console-nodes.json');assert not mapping.exists();mapping.write_text('{}\n');mapping.chmod(0o640);os.chown(mapping,0,gid)
 units={}
 for name,entry in [('phoenix-console','console_gateway.py'),('phoenix-terminal','terminal_broker.py')]:
  units[name+'.service']='''[Unit]
Description=Phoenix loopback transport
After=network.target
[Service]
Type=simple
User=root
Environment=PYTHONDONTWRITEBYTECODE=1
ExecStart=/usr/bin/python3 /opt/daemon/phoenix/execution/'''+entry+'''
Restart=on-failure
RestartSec=5s
NoNewPrivileges=yes
CapabilityBoundingSet=
ProtectSystem=strict
ProtectHome=read-only
PrivateTmp=yes
UMask=0077
MemoryMax=512M
[Install]
WantedBy=multi-user.target
'''
 units['phoenix-staging.service']='''[Unit]
Description=Phoenix peer-checked staging bridge
Requires=phoenix-staging.socket
After=phoenix-staging.socket
[Service]
Type=simple
User=root
ExecStart=/usr/bin/python3 /opt/daemon/phoenix/api/staging_broker.py
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=read-only
PrivateTmp=yes
ReadWritePaths=/opt/daemon/state/phoenix
UMask=0077
MemoryMax=128M
'''
 units['phoenix-staging.socket']='''[Unit]
Description=Phoenix staging control socket
[Socket]
ListenStream=/run/phoenix-staging.sock
SocketUser=root
SocketGroup=phoenix-web
SocketMode=0660
RemoveOnStop=yes
[Install]
WantedBy=sockets.target
'''
 for name,text in units.items():path=pathlib.Path('/etc/systemd/system',name);path.write_text(text);path.chmod(0o644)
 command('systemd-analyze','verify',*units);command('systemctl','daemon-reload');command('systemctl','enable','--now','phoenix-console.service','phoenix-terminal.service','phoenix-staging.socket')
 print(json.dumps({'installed':True,'api_read_only_preserved':True,'provider_map_empty':True,'tokens_generated_in_place':True,'outbound_provider_identity_provisioned':False,'operational_actions_accepted':False}))
if __name__=='__main__':main()
