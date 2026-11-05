#!/usr/bin/python3
"""Resume only a locally owned partial setup; adopt matching native results."""
import json,pathlib,time,uuid
import setup as s
from policy import specs,PREFIX
s.STAGE='resume-owned-setup'
def main():
 state=json.loads(s.STATE.read_text());assert state['schema']=='daemon.wazuh-anomaly-setup.v1' and not state['complete'];assert set(state['created_users'])=={'daemon-anomaly-'+k for k in ['owner','observer','retention']}
 owner=json.loads((s.BASE/'owner.json').read_text());reader=json.loads((s.BASE/'observer.json').read_text())
 # Repair only the exact owned owner source policy; never retain overlapping '*'.
 role=s.ROLE_PREFIX+'owner';_,v=s.api('GET','/_plugins/_security/api/roles/'+role);body={k:v[role].get(k,[]) for k in ['cluster_permissions','index_permissions','tenant_permissions']}
 body['index_permissions']=[{'index_patterns':['wazuh-alerts-4.x-*'],'dls':json.dumps({'terms':{'agent.id':sorted(state['agent_ids'])}},separators=(',',':')),'allowed_actions':['read','indices:admin/mappings/fields/get*','indices_monitor','indices:admin/aliases/get','indices:admin/mappings/get']},{'index_patterns':[PREFIX+'*'],'allowed_actions':['indices_all']}]
 s.api('PUT','/_plugins/_security/api/roles/'+role,body)
 s.configure_lock_template(state);s.write(s.STATE,state)
 models=specs(state['agent_ids'])
 for model in models:
  s.STAGE='resume-find-'+model['name'];status,found=s.api('POST','/_plugins/_anomaly_detection/detectors/_search',{'size':100,'query':{'match_all':{}}},owner,allow=(404,))
  matches=[h for h in found.get('hits',{}).get('hits',[]) if h['_source'].get('name')==model['name']];assert len(matches)<=1,'Duplicate native models require review'
  if matches:
   row=matches[0];d=row['_source'];assert d['indices']==model['indices'] and d.get('result_index')==model['result_index'] and d.get('user',{}).get('name')==owner['username'];ident=row['_id']
  else:
   s.STAGE='resume-create-'+model['name'];_,row=s.api('POST','/_plugins/_anomaly_detection/detectors',model,owner);ident=row['_id'];d=row.get('anomaly_detector',model)
  old=next((m for m in state['models'] if m['name']==model['name']),None)
  if old:assert old['id']==ident
  else:state['models'].append({'id':ident,'name':model['name'],'result_index':model['result_index'],'definition':d});s.write(s.STATE,state)
  _,job=s.api('GET','/_plugins/_anomaly_detection/detectors/'+ident+'?job=true',credential=owner)
  if not (job.get('anomaly_detector_job') or {}).get('enabled'):s.api('POST','/_plugins/_anomaly_detection/detectors/'+ident+'/_start',credential=owner)
 if not state.get('monitor'):
  s.STAGE='resume-monitor'
  monitor={'type':'monitor','monitor_type':'query_level_monitor','name':'daemon-enterprise-anomaly-review','enabled':True,'schedule':{'period':{'interval':1,'unit':'MINUTES'}},'inputs':[{'search':{'indices':[m['result_index'] for m in state['models']],'query':{'size':0,'query':{'bool':{'filter':[{'terms':{'detector_id':[m['id'] for m in state['models']]}},{'range':{'anomaly_grade':{'gte':.7}}},{'range':{'confidence':{'gte':.7}}},{'range':{'data_end_time':{'gte':'now-15m'}}}]}}}}}],'triggers':[{'query_level_trigger':{'id':str(uuid.uuid4()),'name':'Review confident Enterprise behaviour anomaly','severity':'2','condition':{'script':{'lang':'painless','source':'return ctx.results[0].hits.total.value > 0;'}},'actions':[]}}]}
  _,r=s.api('POST','/_plugins/_alerting/monitors',monitor,owner);state['monitor']=r['_id'];s.write(s.STATE,state)
 s.STAGE='resume-readonly-check'
 for m in state['models']:s.api('GET','/_plugins/_anomaly_detection/detectors/'+m['id']+'?job=true',credential=reader)
 denied=s.api('POST','/_plugins/_anomaly_detection/detectors/'+state['models'][0]['id']+'/_stop',credential=reader,allow=(403,))[0];assert denied==403
 s.STAGE='resume-owned-index-replicas';s.stabilize_new_plugin_indices(state);s.write(s.STATE,state)
 _,health=s.api('GET','/_cluster/health?wait_for_status=green&timeout=15s');assert health['status']=='green' and health['unassigned_shards']==0
 state.update(complete=True,completed_at=time.time(),readonly_mutation_denied=True,cluster_status=health['status'],unassigned_shards=health['unassigned_shards']);s.write(s.STATE,state)
 print(json.dumps({'configured':True,'scope_count':len(state['agent_ids']),'models':[{'id':m['id'],'name':m['name']} for m in state['models']],'monitor_created':True,'readonly_mutation_denied':True,'cluster_status':health['status'],'credentials_printed':False}))
if __name__=='__main__':
 try:main()
 except Exception as e:print(json.dumps({'configured':False,'stage':s.STAGE,'error_type':type(e).__name__,'reason':str(e) if isinstance(e,(AssertionError,RuntimeError,AttributeError)) else 'Native configuration failed','frames':[{'file':pathlib.Path(f.filename).name,'line':f.lineno,'function':f.name} for f in __import__('traceback').extract_tb(e.__traceback__)]}));raise SystemExit(1)
