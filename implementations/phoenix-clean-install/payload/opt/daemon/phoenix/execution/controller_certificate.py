"""Run the existing controller renewal service and verify public certificate metadata."""
import datetime,json,socket,subprocess
from pathlib import Path
CERT='/etc/daemon/pki/ctrl-01.crt'
def metadata():
 p=subprocess.run(['openssl','x509','-in',CERT,'-noout','-enddate','-fingerprint','-sha256','-subject','-issuer'],capture_output=True,text=True,timeout=5)
 if p.returncode:raise RuntimeError('Controller certificate metadata is unavailable')
 lines=p.stdout.splitlines();expiry=next(l.split('=',1)[1] for l in lines if l.startswith('notAfter='))
 timestamp=datetime.datetime.strptime(expiry,'%b %d %H:%M:%S %Y %Z').replace(tzinfo=datetime.timezone.utc).timestamp()
 return {'expires_at':timestamp,'fingerprint':next(l for l in lines if 'Fingerprint=' in l),'subject':next(l for l in lines if l.startswith('subject=')),'issuer':next(l for l in lines if l.startswith('issuer='))}
def renew():
 before=metadata()
 try:
  with socket.create_connection(('192.168.80.20',9000),3):pass
 except OSError:raise RuntimeError('Issuing CA is unreachable. Check VM501 power and its certificate service before renewal.')
 p=subprocess.run(['systemctl','start','daemon-pki-renew-ctrl.service'],capture_output=True,text=True,timeout=60)
 if p.returncode:raise RuntimeError('Existing certificate renewal service failed; current certificate has not been marked renewed')
 after=metadata()
 if after['fingerprint']==before['fingerprint'] or after['expires_at']<=before['expires_at']:raise RuntimeError('Renewal completed without a verified newer certificate')
 subprocess.run(['systemctl','start','--no-block','daemon-pki-state.service'],capture_output=True)
 return {'verified':True,'previous_expires_at':before['expires_at'],**after,'days_remaining':(after['expires_at']-datetime.datetime.now(datetime.timezone.utc).timestamp())/86400}
