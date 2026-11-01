"""Pinned read-only inventory RPC; root-managed inputs, dedicated service group."""
import datetime,grp,ipaddress,json,pathlib,stat,time
CONFIG=pathlib.Path('/etc/daemon/phoenix-inventory/transport.json')
CREDENTIAL_ROOT=pathlib.Path('/var/lib/phoenix-inventory/private')
SCHEMA='daemon.phoenix.inventory-transport.v2'
def private_address(value):
 try:ip=ipaddress.ip_address(value)
 except ValueError:raise ValueError('Inventory management address is invalid') from None
 if ip.version!=4 or not any(ip in ipaddress.ip_network(n) for n in ['10.0.0.0/8','172.16.0.0/12','192.168.0.0/16']):raise ValueError('Internal IPv4 management address required')
 return str(ip)
def regular(path,owner,gid,max_size,private=False):
 st=path.lstat();mask=0o137 if private else 0o022
 if not stat.S_ISREG(st.st_mode) or st.st_uid!=owner or st.st_gid!=gid or not 0<st.st_size<=max_size or st.st_mode&mask:raise ValueError('Inventory input has unsafe ownership or permissions')
 return path

def load_config(path=CONFIG,expected_uid=0,credential_root=CREDENTIAL_ROOT,expected_gid=None):
 path=pathlib.Path(path);path.lstat()
 gid=grp.getgrnam('phoenix-inventory').gr_gid if expected_gid is None else expected_gid
 regular(path,expected_uid,gid,8192,True);cfg=json.loads(path.read_text());fields={'schema','node','host','identity_file','known_hosts_file'}
 if not isinstance(cfg,dict) or set(cfg)!=fields or cfg.get('schema')!=SCHEMA or cfg.get('node')!='forge-01':raise ValueError('Inventory transport schema or provider is unsupported')
 cfg['host']=private_address(cfg['host']);root=pathlib.Path(credential_root);st=root.lstat()
 if not stat.S_ISDIR(st.st_mode) or st.st_uid!=expected_uid or st.st_gid!=gid or st.st_mode&0o027:raise ValueError('Inventory credential directory is not protected')
 for key,limit,private in [('identity_file',16384,True),('known_hosts_file',1048576,False)]:
  p=pathlib.Path(cfg[key])
  if not p.is_absolute() or any(x in str(p) for x in ['\r','\n']) or p.parent!=root:raise ValueError('Inventory credential path is outside the designated directory')
  regular(p,expected_uid,gid,limit,private)
 return cfg

def ssh_argv(cfg):
 return ['ssh','-F','/dev/null','-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','GlobalKnownHostsFile=/dev/null','-o','IdentitiesOnly=yes','-o','IdentityAgent=none','-o','ForwardAgent=no','-o','ClearAllForwardings=yes','-o','ConnectTimeout=5','-o','UserKnownHostsFile='+cfg['known_hosts_file'],'-i',cfg['identity_file'],'root@'+cfg['host']]

def validate_payload(payload,cfg):
 if not isinstance(payload,dict) or type(payload.get('transport_contract')) is not int or payload.get('transport_contract')!=1 or payload.get('provider_node')!=cfg['node'] or not isinstance(payload.get('guests'),list) or not payload.get('observed_at'):raise ValueError('Inventory provider contract did not match')
 try:
  at=datetime.datetime.fromisoformat(str(payload['observed_at']).replace('Z','+00:00'))
  if at.tzinfo is None:at=at.replace(tzinfo=datetime.timezone.utc)
  if not -5<=time.time()-at.timestamp()<=180:raise ValueError('Inventory observation is outside its freshness bound')
 except (TypeError,ValueError,OverflowError):raise ValueError('Inventory timestamp is invalid or stale') from None
 return payload
