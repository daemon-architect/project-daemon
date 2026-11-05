#!/usr/bin/python3
"""Create owned native detectors/monitor and separate machine principals.

Run locally as authorized root on the existing Wazuh indexer. No installs,
service restarts, existing-user changes or outbound connections. Secrets are
created locally, never printed, and supplied to runtime units by LoadCredential.
"""
import base64,json,os,pathlib,secrets,ssl,time,urllib.request,urllib.error,sys,uuid
from policy import specs,PREFIX
BASE=pathlib.Path('/etc/daemon/wazuh-anomaly')
STATE=BASE/'setup-state.json'
ROLE_PREFIX='daemon_enterprise_anomaly_'
USER_PREFIX='daemon-anomaly-'
STAGE='initial'

def write(path,v,mode=0o600):
 tmp=path.with_suffix('.pending');tmp.write_text(json.dumps(v,indent=2)+'\n');tmp.chmod(mode);tmp.replace(path)

def api(method,path,data=None,credential=None,allow=()):
 assert path.startswith('/') and not path.startswith('//')
 c=ssl.create_default_context(cafile='/etc/wazuh-indexer/certs/root-ca.pem')
 headers={'Content-Type':'application/json'}
 if credential:headers['Authorization']='Basic '+base64.b64encode((credential['username']+':'+credential['password']).encode()).decode()
 else:c.load_cert_chain('/etc/wazuh-indexer/certs/admin.pem','/etc/wazuh-indexer/certs/admin-key.pem')
 opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPSHandler(context=c))
 req=urllib.request.Request('https://127.0.0.1:9200'+path,data=json.dumps(data).encode() if data is not None else None,method=method,headers=headers)
 try:
  with opener.open(req,timeout=30) as r:return r.status,json.load(r)
 except urllib.error.HTTPError as e:
  if e.code in allow:return e.code,{}
  raise RuntimeError('Native API rejected stage '+STAGE+' with HTTP '+str(e.code)) from None

LOCKS=['.opensearch-alerting-config-lock','.opendistro-job-scheduler-lock']
def configure_lock_template(state):
 name='daemon-enterprise-anomaly-locks';status,old=api('GET','/_index_template/'+name,allow=(404,))
 if status==200:
  templates=old.get('index_templates',[])
  assert len(templates)==1 and templates[0]['index_template'].get('_meta',{}).get('owner')=='project-daemon-anomaly','Unowned lock template; stop'
 else:
  api('PUT','/_index_template/'+name,{'index_patterns':LOCKS,'priority':150,'template':{'settings':{'number_of_shards':1,'number_of_replicas':0,'auto_expand_replicas':'0-1'}},'_meta':{'owner':'project-daemon-anomaly','schema':1}})
 state['lock_template']=name

def stabilize_new_plugin_indices(state):
 # Shard listings include hidden scheduler locks omitted by prefix cat queries.
 _,shards=api('GET','/_cat/shards?format=json&h=index')
 adjusted=[]
 for name in sorted({x['index'] for x in shards}):
  if not (name in LOCKS or name.startswith(('.opensearch-anomaly','.opendistro-anomaly','.opendistro-alerting','.opensearch-alerting'))):continue
  _,settings=api('GET','/'+name+'/_settings');created=int(settings[name]['settings']['index'].get('creation_date','0'))/1000
  if created>=state['created_at']-1:
   api('PUT','/'+name+'/_settings',{'index':{'number_of_replicas':0,'auto_expand_replicas':'0-1'}});adjusted.append(name)
 state['new_plugin_indices']=adjusted

def main():
 global STAGE
 assert os.geteuid()==0
 incoming=json.load(sys.stdin);assert set(incoming)=={'agent_ids'};models=specs(incoming['agent_ids'])
 BASE.mkdir(mode=0o700,exist_ok=True);BASE.chmod(0o700)
 assert not STATE.exists(),'Owned setup already exists; inspect before rerunning'
 _,prior_indices=api('GET','/_cat/indices/.opensearch-anomaly*,.opendistro-anomaly*,.opendistro-alerting*,.opensearch-alerting*?format=json&h=index&expand_wildcards=all',allow=(404,))
 before_indices={x['index'] for x in prior_indices} if isinstance(prior_indices,list) else set()
 state={'schema':'daemon.wazuh-anomaly-setup.v1','created_at':time.time(),'agent_ids':incoming['agent_ids'],'models':[],'created_roles':[],'created_users':[],'monitor':None,'complete':False}
 write(STATE,state)
 def saved():write(STATE,state)
 # Read native permission definitions instead of guessing version-specific names.
 STAGE='native-permissions'
 native={}
 for name in ['anomaly_full_access','anomaly_read_access','alerting_full_access','alerting_read_access']:
  _,v=api('GET','/_plugins/_security/api/roles/'+name);native[name]=v[name]
 dls=json.dumps({'terms':{'agent.id':sorted(incoming['agent_ids'])}},separators=(',',':'))
 result_patterns=[PREFIX+'*']
 roles={
  'owner':{'cluster_permissions':sorted(set(native['anomaly_full_access']['cluster_permissions']+native['alerting_full_access']['cluster_permissions']+['cluster_composite_ops_ro'])),'index_permissions':[{'index_patterns':['wazuh-alerts-4.x-*'],'dls':dls,'allowed_actions':['read','indices:admin/mappings/fields/get*']},{'index_patterns':result_patterns,'allowed_actions':['indices_all']}],'tenant_permissions':[]},
  'observer':{'cluster_permissions':sorted(set(native['anomaly_read_access']['cluster_permissions']+native['alerting_read_access']['cluster_permissions']+['cluster_composite_ops_ro'])),'index_permissions':[{'index_patterns':result_patterns,'allowed_actions':['read']}],'tenant_permissions':[]},
  'retention':{'cluster_permissions':['cluster_composite_ops_ro'],'index_permissions':[{'index_patterns':result_patterns,'allowed_actions':['read','crud']}],'tenant_permissions':[]}}
 # Put metadata permissions in the SAME source DLS entry. A separate wildcard
 # entry bypasses DLS through OpenSearch role-permission union semantics.
 roles['owner']['index_permissions'][0]['allowed_actions'] += ['indices_monitor','indices:admin/aliases/get','indices:admin/mappings/get']
 roles['observer']['cluster_permissions'].append('cluster:admin/opendistro/ad/detector/profile')
 for kind,body in roles.items():
  STAGE='role-'+kind;role=ROLE_PREFIX+kind;user=USER_PREFIX+kind
  assert api('GET','/_plugins/_security/api/roles/'+role,allow=(404,))[0]==404,'Existing role requires review'
  assert api('GET','/_plugins/_security/api/internalusers/'+user,allow=(404,))[0]==404,'Existing principal requires review'
  api('PUT','/_plugins/_security/api/roles/'+role,body);state['created_roles'].append(role);saved()
  credential={'username':user,'password':'Aa9!'+secrets.token_urlsafe(40)};write(BASE/(kind+'.json'),credential)
  import crypt
  assert crypt.METHOD_BLOWFISH in crypt.methods,'Native bcrypt provider unavailable'
  password_hash=crypt.crypt(credential['password'],crypt.mksalt(crypt.METHOD_BLOWFISH,rounds=4096));assert password_hash.startswith(('$2a$','$2b$','$2y$'))
  api('PUT','/_plugins/_security/api/internalusers/'+user,{'hash':password_hash,'backend_roles':['daemon-enterprise-anomaly'],'opendistro_security_roles':[role]});state['created_users'].append(user);saved()
 owner=json.loads((BASE/'owner.json').read_text())
 STAGE='result-template'
 template='daemon-enterprise-anomaly-results'
 assert api('GET','/_index_template/'+template,allow=(404,))[0]==404,'Existing result template requires review'
 api('PUT','/_index_template/'+template,{'index_patterns':[PREFIX+'*'],'priority':120,'template':{'settings':{'number_of_shards':1,'number_of_replicas':0}},'_meta':{'owner':'project-daemon-anomaly','schema':1}});state['template']=template;saved()
 configure_lock_template(state);saved()
 for model in models:
  STAGE='validate-'+model['name'];_,validation=api('POST','/_plugins/_anomaly_detection/detectors/_validate/detector',model,owner);assert not validation,'Owner/source validation failed'
  STAGE='create-'+model['name'];_,r=api('POST','/_plugins/_anomaly_detection/detectors',model,owner);ident=r['_id'];state['models'].append({'id':ident,'name':model['name'],'result_index':model['result_index'],'definition':r.get('anomaly_detector',model)});saved()
  STAGE='start-'+model['name'];api('POST','/_plugins/_anomaly_detection/detectors/'+ident+'/_start',credential=owner)
 STAGE='alert-monitor'
 monitor={'type':'monitor','monitor_type':'query_level_monitor','name':'daemon-enterprise-anomaly-review','enabled':True,'schedule':{'period':{'interval':1,'unit':'MINUTES'}},'inputs':[{'search':{'indices':[m['result_index'] for m in state['models']],'query':{'size':0,'query':{'bool':{'filter':[{'terms':{'detector_id':[m['id'] for m in state['models']]}},{'range':{'anomaly_grade':{'gte':.7}}},{'range':{'confidence':{'gte':.7}}},{'range':{'data_end_time':{'gte':'now-15m'}}}]}}}}}],'triggers':[{'query_level_trigger':{'id':str(uuid.uuid4()),'name':'Review confident Enterprise behaviour anomaly','severity':'2','condition':{'script':{'lang':'painless','source':'return ctx.results[0].hits.total.value > 0;'}},'actions':[]}}]}
 _,r=api('POST','/_plugins/_alerting/monitors',monitor,owner);state['monitor']=r['_id'];saved()
 # Runtime only receives the scoped read account; verify its real permissions.
 STAGE='readonly-permissions';reader=json.loads((BASE/'observer.json').read_text())
 for model in state['models']:api('GET','/_plugins/_anomaly_detection/detectors/'+model['id']+'?job=true',credential=reader)
 denied=api('POST','/_plugins/_anomaly_detection/detectors/'+state['models'][0]['id']+'/_stop',credential=reader,allow=(403,))[0];assert denied==403,'Observer can mutate detectors'
 STAGE='new-plugin-replicas';stabilize_new_plugin_indices(state);saved()
 STAGE='acceptance';_,health=api('GET','/_cluster/health?wait_for_status=green&timeout=15s');assert health['status']=='green' and health['unassigned_shards']==0,'New detector storage not healthy';state.update(complete=True,completed_at=time.time(),readonly_mutation_denied=True,cluster_status=health['status'],unassigned_shards=health['unassigned_shards']);saved()
 print(json.dumps({'configured':True,'models':[{'id':m['id'],'name':m['name']} for m in state['models']],'scope_count':len(state['agent_ids']),'monitor_created':bool(state['monitor']),'read_account_mutation_denied':True,'cluster_status':health['status'],'unassigned_shards':health['unassigned_shards'],'credentials_root_private':True,'software_installed':False,'services_restarted':False}))
if __name__=='__main__':
 os.umask(0o077)
 try:main()
 except Exception as e:print(json.dumps({'configured':False,'stage':STAGE,'error_type':type(e).__name__,'reason':str(e) if isinstance(e,(AssertionError,RuntimeError)) else 'Native configuration failed'}));raise SystemExit(1)
