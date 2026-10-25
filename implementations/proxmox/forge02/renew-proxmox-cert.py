#!/usr/bin/python3
"""Renew Proxmox HTTPS identity using mTLS; no CA signing credential on host."""
import datetime,json,os,pathlib,ssl,subprocess,sys,urllib.request,fcntl
lock=open('/run/daemon-proxmox-cert-renew.lock','w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
p=pathlib.Path('/etc/daemon/proxmox-tls');cert=p/'tls.crt';key=p/'tls.key';root=p/'root-ca.crt'
info=ssl._ssl._test_decode_cert(str(cert))
remaining=ssl.cert_time_to_seconds(info['notAfter'])-datetime.datetime.now(datetime.timezone.utc).timestamp()
if remaining>7*86400 and '--force' not in sys.argv:
 print(json.dumps({'renewal_needed':False,'days_remaining':round(remaining/86400,1)}));sys.exit(0)
ctx=ssl.create_default_context(cafile=str(root));ctx.minimum_version=ssl.TLSVersion.TLSv1_2;ctx.load_cert_chain(str(cert),str(key))
req=urllib.request.Request('https://daemon-ca-issuing.daemon.home.arpa:9000/renew',data=b'{}',headers={'Content-Type':'application/json'},method='POST')
with urllib.request.urlopen(req,context=ctx,timeout=20) as response:v=json.load(response)
chain=v.get('certChain');assert isinstance(chain,list) and chain and all('BEGIN CERTIFICATE' in s for s in chain)
tmp=p/'tls.crt.pending';tmp.write_text('\n'.join(chain));tmp.chmod(0o600)
subprocess.run(['openssl','verify','-CAfile',str(root),'-untrusted',str(tmp),str(tmp)],check=True,capture_output=True)
def pub(args):return subprocess.check_output(['openssl']+args,stderr=subprocess.DEVNULL)
assert pub(['x509','-in',str(tmp),'-pubkey','-noout'])==pub(['pkey','-in',str(key),'-pubout'])
new=ssl._ssl._test_decode_cert(str(tmp));assert new['subject']==info['subject'] and new.get('subjectAltName')==info.get('subjectAltName')
old=cert.read_bytes();(p/'tls.crt.previous').write_bytes(old);os.replace(tmp,cert)
try:
 subprocess.run(['pvenode','cert','set',str(cert),str(key),'--force','1','--restart','1'],check=True,capture_output=True,timeout=30)
 subprocess.run(['systemctl','is-active','--quiet','pveproxy'],check=True)
except Exception:
 cert.write_bytes(old);subprocess.run(['pvenode','cert','set',str(cert),str(key),'--force','1','--restart','1'],capture_output=True,timeout=30);raise
print(json.dumps({'renewed':True,'expires':new['notAfter'],'private_key_retained_on_host':True}))
