"""Establish native pull replication without exporting private key material."""
import json,sys,time
from pathlib import Path
sys.path.insert(0,'/home/operator/daemon-ops');import tls_logging as t
sys.path.insert(0,'/home/operator/daemon-ops/caladan-migration');import access
ROOT=Path(__file__).parent
# Host public key is read through the established authorized connection, not keyscan.
v=t.host('arrakis',r'''import json,pathlib
print(json.dumps({'host_key':pathlib.Path('/etc/ssh/ssh_host_ed25519_key.pub').read_text().strip()}))''')
code=r'''import json
from truenas_api_client import Client
with Client(log_py_exceptions=False) as c:
 name='Arrakis migration pull'
 rows=c.call('keychaincredential.query',[['name','=',name]])
 if rows:r=rows[0]
 else:r=c.call('keychaincredential.setup_ssh_connection',{'private_key':{'generate_key':True,'name':'Arrakis migration pull key'},'connection_name':name,'setup_type':'MANUAL','manual_setup':{'host':'192.168.80.11','port':22,'username':'arrakis-replication','remote_host_key':HOSTKEY,'connect_timeout':10}})
 a=r['attributes'];k=c.call('keychaincredential.query',[['id','=',a['private_key']]])[0]
 assert a['username']=='arrakis-replication' and a['host']=='192.168.80.11'
 print(json.dumps({'credential_id':r['id'],'public_key':k['attributes']['public_key']}))
'''.replace('HOSTKEY',repr(v['host_key']))
k=access.run(code,timeout=60)
state={'observed_at':time.time(),'credential_id':k['credential_id'],'private_key_exported':False,'host_key_verified_via_existing_access':True}
# Public key only is transferred to source; private key remains native Caladan keychain.
source_code=r'''import json,sys,subprocess
from truenas_api_client import Client
v=json.load(sys.stdin);name='arrakis-replication';home='/mnt/Datastore00/HOME/arrakis-replication'
key='restrict,from="192.168.80.13" '+v['public_key'].strip()
with Client(log_py_exceptions=False) as c:
 rows=c.call('user.query',[['username','=',name]])
 if rows:
  u=rows[0];assert u['home']==home and not u['roles'] and not u['sudo_commands_nopasswd']
  c.call('user.update',u['id'],{'sshpubkey':key})
 else:
  uid=c.call('user.create',{'username':name,'full_name':'Temporary Arrakis snapshot sender','group_create':True,'home':'/mnt/Datastore00/HOME','home_create':True,'home_mode':'700','shell':'/usr/bin/bash','smb':False,'password_disabled':True,'ssh_password_enabled':False,'sshpubkey':key,'sudo_commands':[],'sudo_commands_nopasswd':[]})
 u=c.call('user.query',[['username','=',name]])[0]
 assert not u['roles'] and not u['sudo_commands'] and not u['sudo_commands_nopasswd'] and u['password_disabled'] and not u['ssh_password_enabled']
 datasets=['Datastore00/'+x for x in ['BACKUP','DATA','HOME','ISO','MEDIA','TIME_MACHINE_X','VM','daemon-logs']]
 for d in datasets:subprocess.run(['zfs','allow','-u',name,'send',d],check=True,capture_output=True)
 print(json.dumps({'user_id':u['id'],'username':name,'administrator':False,'sudo':False,'password_authentication':False,'source_restricted':True,'delegated_permissions':['send'],'datasets':datasets}))
'''
wrapper="import traceback,json\ntry:\n exec("+repr(source_code)+")\nexcept Exception as e:\n msg=str(e)\n for value in [v.get('public_key','') if 'v' in globals() else '']:\n  if value:msg=msg.replace(value,'<PUBLIC_KEY>')\n print(json.dumps({'setup_failed':True,'type':type(e).__name__,'message':msg[:800]}))"
u=t.host('arrakis',wrapper,{'public_key':k['public_key']},timeout=60)
if u.get('setup_failed'):
 print(json.dumps(u));sys.exit(1)
state.update(u)
# Native API performs the first authentication/listing check.
try:
 r=access.run('''import json
from truenas_api_client import Client
with Client(log_py_exceptions=False) as c:
 d=c.call('replication.list_datasets','SSH',CREDENTIAL)
 print(json.dumps({'native_ssh_verified':True,'dataset_count':len(d)}))
'''.replace('CREDENTIAL',str(k['credential_id'])),timeout=60)
 state.update(r)
except Exception as e:state.update(native_ssh_verified=False,error_type=type(e).__name__)
(ROOT/'replication-connection.json').write_text(json.dumps(state,indent=2)+'\n')
print(json.dumps(state))
