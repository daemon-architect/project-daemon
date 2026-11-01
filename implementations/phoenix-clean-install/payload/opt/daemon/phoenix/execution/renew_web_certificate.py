"""Renew Phoenix's server certificate atomically; never replace a valid certificate on failure."""
import pathlib,subprocess,tempfile,shutil,ssl,os
P=pathlib.Path('/etc/daemon/pki/phoenix')
with tempfile.TemporaryDirectory(prefix='renew-',dir=P) as work:
 candidate=pathlib.Path(work)/'tls.crt'
 shutil.copy2(P/'tls.crt',candidate)
 step=shutil.which('step')
 r=subprocess.run([step,'ca','renew',str(candidate),str(P/'tls.key'),'--force','--ca-url','https://daemon-ca-issuing.daemon.home.arpa:9000','--root',str(P/'root-ca.crt')],capture_output=True,text=True,timeout=35)
 if r.returncode:raise SystemExit('Phoenix certificate renewal failed; current certificate retained')
 r=subprocess.run(['openssl','verify','-CAfile',str(P/'root-ca.crt'),'-untrusted',str(candidate),str(candidate)],capture_output=True,text=True,timeout=10)
 if r.returncode:raise SystemExit('Renewed Phoenix certificate chain rejected')
 metadata=ssl._ssl._test_decode_cert(str(candidate))
 if ('DNS','phoenix.daemon.home.arpa') not in metadata.get('subjectAltName',[]):raise SystemExit('Renewed Phoenix identity rejected')
 ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain(str(candidate),str(P/'tls.key'))
 candidate.chmod(0o644);os.replace(candidate,P/'tls.crt')
print('Phoenix certificate renewed and validated; new TLS connections load it automatically.')
