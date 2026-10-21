"""Refresh a validated existing indexer credential without exporting it or deleting queues."""
import json,pathlib,ssl,urllib.request,base64,xml.etree.ElementTree as E,subprocess,shutil,time

def apply():
 root=pathlib.Path('/var/ossec');x=E.fromstring('<all>'+(root/'etc/ossec.conf').read_text()+'</all>').find('.//indexer')
 ctx=ssl.create_default_context(cafile=x.findtext('ssl/certificate_authorities/ca'));ctx.load_cert_chain(x.findtext('ssl/certificate'),x.findtext('ssl/key'))
 secret=json.loads(pathlib.Path('/opt/daemon/infrastructure-security/credentials.json').read_text())['indexer']['admin']
 q=urllib.request.Request(x.findtext('hosts/host')+'/_cluster/health',headers={'Authorization':'Basic '+base64.b64encode(('admin:'+secret).encode()).decode()})
 with urllib.request.urlopen(q,context=ctx,timeout=8) as f:assert f.status==200 and json.load(f)['status'] in ['green','yellow']
 assert shutil.disk_usage('/').free>2*1024**3
 cp=pathlib.Path('/var/lib/daemon/security-hardening')/('indexer-keystore-'+str(time.time_ns()));cp.mkdir(parents=True,mode=0o700)
 def run(*args,**kwargs):return subprocess.run(args,capture_output=True,timeout=90,**kwargs)
 assert run('systemctl','stop','wazuh-manager').returncode==0
 try:
  shutil.copytree(root/'queue/keystore',cp/'keystore')
  for key,value in [('username','admin'),('password',secret)]:
   assert run(str(root/'bin/wazuh-keystore'),'-f','indexer','-k',key,input=(value+'\n').encode()).returncode==0,'Keystore refresh failed'
  assert run('systemctl','start','wazuh-manager').returncode==0,'Manager start failed'
 except Exception:
  run('systemctl','stop','wazuh-manager')
  if (cp/'keystore').exists():
   (root/'queue/keystore').rename(cp/'failed-keystore');shutil.copytree(cp/'keystore',root/'queue/keystore')
  run('systemctl','start','wazuh-manager');raise
 return {'credential_validated':True,'keystore_refreshed':True,'manager_active':run('systemctl','is-active','wazuh-manager').stdout.strip()==b'active','queues_deleted':False,'checkpoint':str(cp),'observed_at':time.time()}
if __name__=='__main__':print(json.dumps(apply()))
