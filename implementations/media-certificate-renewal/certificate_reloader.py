#!/usr/bin/python3
"""Verify downloader certificate delivery; reconcile already-loaded identity before any restart."""
import argparse,hashlib,ipaddress,json,os,pathlib,pwd,re,shutil,socket,ssl,stat,subprocess,time,uuid
CONFIG=pathlib.Path('/etc/daemon/media-cert-reload.json')
CERT=pathlib.Path('/etc/daemon/media-web/tls.crt')
KEY=pathlib.Path('/etc/daemon/media-web/tls.key')
CA=pathlib.Path('/etc/daemon/media-web/root-ca.crt')
STATE=pathlib.Path('/var/lib/daemon/media-web-loaded-cert.sha256')
DEST=pathlib.Path('/var/lib/sabnzbd/tls')
REQUIRED=('wg-quick@proton-media.service','daemon-proton-policy.service','daemon-proton-guard.service','daemon-usenet-policy.service','daemon-usenet-guard.service')
CLIENTS=('qbittorrent-nox@media-download.service','daemon-sabnzbd.service')
class CheckFailed(RuntimeError):pass

def endpoint(unit):
 if unit==CLIENTS[0]:return 443,'/api/v2/app/version',{'200','403'}
 if unit==CLIENTS[1]:return 8443,'/login/',{'200','401'}
 raise CheckFailed('Unknown certificate consumer')

def active_consumers(properties):
 out=[]
 for unit in CLIENTS:
  p=properties(unit)
  if p.get('LoadState')=='not-found':continue
  if p.get('LoadState')!='loaded':raise CheckFailed('Consumer unit cannot be inspected')
  if p.get('ActiveState')=='active':out.append(unit)
  elif p.get('ActiveState')!='inactive':raise CheckFailed('Consumer is failed or transitioning')
 return out

def reconcile(backend,reconcile_only=False):
 backend.guards();identity=backend.source_identity();units=active_consumers(backend.properties)
 if not units:return {'certificate_loaded':False,'reload_needed':False,'status':'waiting_for_active_consumers','application_restarted':False}
 if backend.files_match() and backend.served_identity_matches(units,identity):
  written=backend.record(identity)
  return {'certificate_loaded':True,'reload_needed':False,'receipt_reconciled':written,'application_restarted':False}
 if reconcile_only:raise CheckFailed('Reconciliation requires the current certificate to be served; applications were not changed')
 backend.guards();backend.install()
 for unit in units:
  if backend.properties(unit).get('ActiveState')!='active':raise CheckFailed('Consumer stopped before certificate reload; state preserved')
  backend.restart(unit)
 if not backend.served_identity_matches(units,identity):raise CheckFailed('Certificate identity did not activate; receipt not accepted')
 backend.record(identity)
 return {'certificate_loaded':True,'reload_needed':True,'receipt_reconciled':True,'application_restarted':True}

class Backend:
 def __init__(self,config):
  name=config.get('server_name');address=config.get('address')
  if not isinstance(name,str) or len(name)>253 or not re.fullmatch(r'[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?',name) or '..' in name:raise CheckFailed('Invalid local certificate name')
  try:ip=ipaddress.ip_address(address)
  except (ValueError,TypeError):raise CheckFailed('Invalid local consumer address') from None
  if ip.version!=4 or not any(ip in ipaddress.ip_network(n) for n in ['10.0.0.0/8','172.16.0.0/12','192.168.0.0/16']):raise CheckFailed('Consumer address must remain on the private management path')
  self.name=name;self.address=str(ip);self.digest=None
 def run(self,args,timeout=35):
  p=subprocess.run(args,capture_output=True,text=True,timeout=timeout)
  if p.returncode:raise CheckFailed('Certificate command failed; inspect protected local diagnostics')
  return p
 def guards(self):
  for unit in REQUIRED:
   if subprocess.run(['systemctl','is-active','--quiet',unit],capture_output=True).returncode:raise CheckFailed('A VPN or privacy-guard prerequisite is inactive')
 def properties(self,unit):
  p=self.run(['systemctl','show',unit,'-p','LoadState','-p','ActiveState']);return dict(x.split('=',1) for x in p.stdout.splitlines() if '=' in x)
 def source_identity(self):
  self.run(['openssl','x509','-in',str(CERT),'-checkend','86400','-noout'])
  self.run(['openssl','verify','-CAfile',str(CA),'-untrusted',str(CERT),str(CERT)])
  if self.run(['openssl','x509','-in',str(CERT),'-pubkey','-noout']).stdout!=self.run(['openssl','pkey','-in',str(KEY),'-pubout']).stdout:raise CheckFailed('TLS certificate and private key do not match')
  raw=CERT.read_bytes();block=re.search(b'-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----',raw,re.S)
  if not block:raise CheckFailed('Certificate leaf unavailable')
  self.digest=hashlib.sha256(raw+KEY.read_bytes()).hexdigest()
  return ssl.PEM_cert_to_DER_cert(block.group().decode('ascii'))
 def files_match(self):
  return (DEST/'tls.crt').is_file() and (DEST/'tls.key').is_file() and (DEST/'tls.crt').read_bytes()==CERT.read_bytes() and (DEST/'tls.key').read_bytes()==KEY.read_bytes()
 def served_identity_matches(self,units,identity):
  context=ssl.create_default_context(cafile=str(CA))
  for unit in units:
   port,path,statuses=endpoint(unit)
   try:
    with socket.create_connection((self.address,port),timeout=10) as raw:
     with context.wrap_socket(raw,server_hostname=self.name) as peer:served=peer.getpeercert(binary_form=True)
   except (OSError,ssl.SSLError):raise CheckFailed('Consumer TLS unavailable; no speculative restart requested') from None
   if served!=identity:return False
   p=self.run(['curl','--noproxy','*','--silent','--show-error','--output','/dev/null','--write-out','%{http_code}','--resolve',self.name+':'+str(port)+':'+self.address,'--cacert',str(CA),'https://'+self.name+(':'+str(port) if port!=443 else '')+path],15)
   if p.stdout not in statuses:raise CheckFailed('Consumer HTTPS response unexpected; no receipt accepted')
  return True
 def install(self):
  DEST.mkdir(mode=0o700,exist_ok=True);user=pwd.getpwnam('sabnzbd');directory=os.open(DEST,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
  try:
   st=os.fstat(directory)
   if st.st_uid not in [0,user.pw_uid] or st.st_mode&0o022:raise CheckFailed('Unsafe TLS destination directory')
   os.fchown(directory,user.pw_uid,user.pw_gid)
   for source,name in [(CERT,'tls.crt'),(KEY,'tls.key')]:
    temporary='.rotate-'+uuid.uuid4().hex;fd=os.open(temporary,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=directory)
    try:
     with os.fdopen(fd,'wb') as target:
      target.write(source.read_bytes());target.flush();os.fsync(target.fileno());os.fchmod(target.fileno(),0o600);os.fchown(target.fileno(),user.pw_uid,user.pw_gid)
     os.replace(temporary,name,src_dir_fd=directory,dst_dir_fd=directory)
    finally:
     try:os.unlink(temporary,dir_fd=directory)
     except FileNotFoundError:pass
  finally:os.close(directory)
 def restart(self,unit):self.run(['systemctl','restart',unit],45);time.sleep(2)
 def record(self,identity):
  if self.digest is None:raise CheckFailed('Source identity was not checked')
  if STATE.is_file() and STATE.read_text().strip()==self.digest:return False
  STATE.parent.mkdir(parents=True,exist_ok=True);temp=STATE.with_name(STATE.name+'.pending');temp.write_text(self.digest+'\n');temp.chmod(0o600);os.replace(temp,STATE);return True

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--reconcile-loaded',action='store_true');args=parser.parse_args()
 if os.geteuid()!=0:raise CheckFailed('Root required')
 s=CONFIG.lstat()
 if not stat.S_ISREG(s.st_mode) or s.st_uid!=0 or s.st_mode&0o077 or s.st_size>8192:raise CheckFailed('Unsafe local certificate-reload configuration')
 config=json.loads(CONFIG.read_text())
 if set(config)!={'server_name','address'}:raise CheckFailed('Unexpected local configuration schema')
 print(json.dumps(reconcile(Backend(config),args.reconcile_loaded)))
if __name__=='__main__':main()
