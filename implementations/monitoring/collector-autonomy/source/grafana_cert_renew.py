#!/usr/bin/python3
"""Renew Grafana's internal-CA server identity without storing a provisioner secret."""
import datetime,json,os,pathlib,ssl,subprocess,sys,urllib.request
sys.path.insert(0,'/usr/local/lib/daemon')
from grafana_renewal_health import wait_for_health
p=pathlib.Path('/etc/grafana/daemon-pki');cert=p/'tls.crt';key=p/'tls.key';root=p/'root-ca.crt'
info=ssl._ssl._test_decode_cert(str(cert))
remaining=ssl.cert_time_to_seconds(info['notAfter'])-datetime.datetime.now(datetime.timezone.utc).timestamp()
if remaining>7*86400 and '--force' not in sys.argv:
 print(json.dumps({'renewal_needed':False,'days_remaining':round(remaining/86400,1)}));sys.exit(0)
ctx=ssl.create_default_context(cafile=str(root));ctx.minimum_version=ssl.TLSVersion.TLSv1_2;ctx.load_cert_chain(str(cert),str(key))
req=urllib.request.Request('https://<ISSUING_CA_DNS>:9000/renew',data=b'{}',headers={'Content-Type':'application/json'},method='POST')
with urllib.request.urlopen(req,context=ctx,timeout=20) as response:v=json.load(response)
chain=v.get('certChain');assert isinstance(chain,list) and chain and all(isinstance(s,str) and 'BEGIN CERTIFICATE' in s for s in chain)
tmp=p/'tls.crt.pending';tmp.write_text('\n'.join(chain));tmp.chmod(0o644)
subprocess.run(['openssl','verify','-CAfile',str(root),'-untrusted',str(tmp),str(tmp)],check=True,capture_output=True)
def pub(args):return subprocess.check_output(['openssl']+args,stderr=subprocess.DEVNULL)
assert pub(['x509','-in',str(tmp),'-pubkey','-noout'])==pub(['pkey','-in',str(key),'-pubout'])
new=ssl._ssl._test_decode_cert(str(tmp));assert new['subject']==info['subject'] and new.get('subjectAltName')==info.get('subjectAltName')
assert new['notAfter']!=info['notAfter']
old=cert.read_bytes();os.replace(tmp,cert)
try:
 subprocess.run(['systemctl','restart','grafana-server'],check=True,capture_output=True,timeout=40)
 report=wait_for_health('https://<GRAFANA_CERTIFICATE_DNS>:3000/api/health',ssl.create_default_context(cafile=str(root)),timeout=90)
 assert report['healthy'],'Grafana health check failed after renewal: '+str(report['last_error_type'])
except Exception:
 cert.write_bytes(old);cert.chmod(0o644);subprocess.run(['systemctl','restart','grafana-server'],capture_output=True,timeout=40);raise
print(json.dumps({'renewed':True,'expires':new['notAfter'],'private_key_retained_on_host':True,'grafana_healthy':True,'readiness':report}))
