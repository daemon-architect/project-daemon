#!/usr/bin/python3
"""Provision a dedicated pinned key and an exact forced inventory reader."""
import argparse,base64,fcntl,grp,hashlib,ipaddress,json,os,pathlib,pwd,shutil,socket,stat,subprocess,time
STATE_ROOT=pathlib.Path('/var/lib/phoenix-inventory')
ROOT=STATE_ROOT/'private'
CONFIG=pathlib.Path('/etc/daemon/phoenix-inventory/transport.json')
READER=pathlib.Path('/usr/local/libexec/daemon-phoenix-inventory-reader')
TAG='daemon-phoenix-inventory-v1'
FORCED='/usr/bin/python3 -I '+str(READER)
def ipv4(value):
 ip=ipaddress.ip_address(value)
 if ip.version!=4 or not any(ip in ipaddress.ip_network(n) for n in ['10.0.0.0/8','172.16.0.0/12','192.168.0.0/16']):raise ValueError('Internal IPv4 management address required')
 return str(ip)
def public_key(value):
 parts=value.strip().split()
 if len(parts) not in [2,3] or parts[0]!='ssh-ed25519':raise ValueError('One Ed25519 public key required')
 blob=base64.b64decode(parts[1],validate=True)
 if len(blob)!=51 or blob[:19]!=b'\x00\x00\x00\x0bssh-ed25519\x00\x00\x00\x20':raise ValueError('Invalid Ed25519 public key structure')
 return parts[0]+' '+parts[1]
def authorized_line(key,address):return 'restrict,from="'+ipv4(address)+'",command="'+FORCED+'" '+public_key(key)+' '+TAG

def append_authorized(path,line):
 # Proxmox deliberately links this path to its cluster-managed key file.
 if path.is_symlink():
  if path!=pathlib.Path('/root/.ssh/authorized_keys') or path.resolve()!=pathlib.Path('/etc/pve/priv/authorized_keys'):raise ValueError('Unexpected authorized-key symlink')
  path=path.resolve()
 lock_path=pathlib.Path('/run/lock/daemon-phoenix-inventory-key.lock');lock_fd=os.open(lock_path,os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600)
 with os.fdopen(lock_fd,'a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX);fd=os.open(path,os.O_RDWR|os.O_APPEND|os.O_CREAT|os.O_NOFOLLOW,0o600)
  with os.fdopen(fd,'r+b') as stream:
   st=os.fstat(stream.fileno())
   if not stat.S_ISREG(st.st_mode) or st.st_uid!=0 or st.st_mode&0o077:raise ValueError('Unsafe existing authorized-key file')
   old=stream.read();text=old.decode()
   if line in text.splitlines():return False
   key=public_key(line.split('" ',1)[1]);blob=key.split()[1]
   if any(TAG in row or blob in row for row in text.splitlines()):raise ValueError('Existing key or managed label conflicts; review before changing it')
   addition=(('\n' if old and not old.endswith(b'\n') else '')+line+'\n').encode()
   if os.write(stream.fileno(),addition)!=len(addition):raise OSError('Incomplete authorization append')
   os.fsync(stream.fileno());after=path.read_bytes()
   if not after.startswith(old) or line not in after.decode().splitlines():raise OSError('Existing authorization prefix or new line failed verification')
 return True


def controller(args):
 host=ipv4(args.host);assert args.node=='forge-01';assert not ROOT.exists() and not CONFIG.exists(),'Existing identity/configuration refused'
 try:
  account=pwd.getpwnam('phoenix-inventory');assert 0<account.pw_uid<1000 and account.pw_shell in ['/usr/sbin/nologin','/sbin/nologin','/bin/false'],'Existing inventory identity is unsuitable'
 except KeyError:
  subprocess.run(['useradd','--system','--user-group','--no-create-home','--home-dir','/nonexistent','--shell','/usr/sbin/nologin','phoenix-inventory'],check=True,capture_output=True,timeout=15);account=pwd.getpwnam('phoenix-inventory')
 gid=grp.getgrnam('phoenix-inventory').gr_gid;web_gid=grp.getgrnam('phoenix-web').gr_gid
 source=pathlib.Path(args.known_hosts_file);st=source.stat();assert st.st_uid==0 and not st.st_mode&0o022,'Trusted host-key input is unsafe'
 result=subprocess.run(['ssh-keygen','-F',host,'-f',str(source)],capture_output=True,text=True,check=True,timeout=10);lines=[x for x in result.stdout.splitlines() if x and not x.startswith('#')];assert lines,'No previously verified host pin found'
 STATE_ROOT.mkdir(mode=0o750,exist_ok=True);STATE_ROOT.chmod(0o750);os.chown(STATE_ROOT,account.pw_uid,web_gid);ROOT.mkdir(mode=0o750);os.chown(ROOT,0,gid)
 if args.reuse_identity_directory:
  previous=pathlib.Path(args.reuse_identity_directory);st=previous.lstat();assert stat.S_ISDIR(st.st_mode) and st.st_uid==0 and not st.st_mode&0o077,'Unsafe previous identity directory'
  for name in ['id_ed25519','id_ed25519.pub']:
   src=previous/name;st=src.lstat();assert stat.S_ISREG(st.st_mode) and st.st_uid==0 and not st.st_mode&0o022,'Unsafe previous identity input';shutil.copyfile(src,ROOT/name)
 else:subprocess.run(['ssh-keygen','-q','-t','ed25519','-N','','-C',TAG,'-f',str(ROOT/'id_ed25519')],check=True,capture_output=True,timeout=20)
 (ROOT/'known_hosts').write_text('\n'.join(lines)+'\n')
 for name in ['id_ed25519','id_ed25519.pub','known_hosts']:(ROOT/name).chmod(0o640);os.chown(ROOT/name,0,gid)
 CONFIG.parent.mkdir(parents=True,exist_ok=True,mode=0o750);CONFIG.parent.chmod(0o750);os.chown(CONFIG.parent,0,gid)
 cfg={'schema':'daemon.phoenix.inventory-transport.v2','node':args.node,'host':host,'identity_file':str(ROOT/'id_ed25519'),'known_hosts_file':str(ROOT/'known_hosts')};fd=os.open(CONFIG,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o640)
 with os.fdopen(fd,'w') as stream:stream.write(json.dumps(cfg,indent=2)+'\n');stream.flush();os.fsync(stream.fileno())
 os.chown(CONFIG,0,gid);CONFIG.chmod(0o640)
 print(json.dumps({'provisioned':True,'role':'controller','service_identity':'phoenix-inventory','key_root_managed':True,'key_readable_only_to_dedicated_group':True,'private_key_retained_on_controller':True,'public_key_file':str(ROOT/'id_ed25519.pub'),'existing_key_reused':bool(args.reuse_identity_directory)}))


def hypervisor(args):
 assert socket.gethostname().split('.')[0].lower()=='forge-01','Approved hypervisor identity required';assert shutil.which('pvesh'),'Proxmox CLI required';address=ipv4(args.controller_address);source=pathlib.Path(args.reader_source);body=source.read_bytes();assert hashlib.sha256(body).hexdigest()==args.reader_sha256;compile(body,str(READER),'exec');line=authorized_line(pathlib.Path(args.public_key_file).read_text(),address)
 READER.parent.mkdir(parents=True,exist_ok=True)
 if READER.exists():assert not READER.is_symlink() and READER.stat().st_uid==0 and READER.read_bytes()==body,'Existing reader source differs'
 else:
  fd=os.open(READER,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o644)
  with os.fdopen(fd,'wb') as stream:stream.write(body);stream.flush();os.fsync(stream.fileno())
 keys=pathlib.Path('/root/.ssh');keys.mkdir(mode=0o700,exist_ok=True);assert not keys.is_symlink() and keys.stat().st_uid==0 and not keys.stat().st_mode&0o077;added=append_authorized(keys/'authorized_keys',line)
 print(json.dumps({'provisioned':True,'role':'hypervisor','fixed_reader_sha256':args.reader_sha256,'restricted_key_added':added,'other_keys_preserved':True,'password_authentication_changed':False}))

def main():
 parser=argparse.ArgumentParser();sub=parser.add_subparsers(dest='role',required=True);c=sub.add_parser('controller');c.add_argument('--host',required=True);c.add_argument('--node',choices=['forge-01'],default='forge-01');c.add_argument('--known-hosts-file',required=True);c.add_argument('--reuse-identity-directory');h=sub.add_parser('hypervisor');h.add_argument('--controller-address',required=True);h.add_argument('--reader-source',required=True);h.add_argument('--reader-sha256',required=True);h.add_argument('--public-key-file',required=True);a=parser.parse_args();assert os.geteuid()==0,'Run as root';controller(a) if a.role=='controller' else hypervisor(a)
if __name__=='__main__':main()
