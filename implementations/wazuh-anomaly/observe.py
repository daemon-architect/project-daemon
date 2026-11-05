#!/usr/bin/python3
"""Read owned native anomaly results using a scoped, read-only credential."""
import base64,json,os,pathlib,re,ssl,time,urllib.request,urllib.error,math
from policy import summarize
CONFIG=pathlib.Path('/usr/local/libexec/daemon-wazuh-anomaly/models.json')
STATE=pathlib.Path('/var/lib/daemon-wazuh-anomaly')

def main():
 started=time.time();cfg=json.loads(CONFIG.read_text());credroot=pathlib.Path(os.environ['CREDENTIALS_DIRECTORY']);credential=json.loads((credroot/'indexer').read_text());assert credential['username']=='daemon-anomaly-observer'
 context=ssl.create_default_context(cafile=str(credroot/'ca'));opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPSHandler(context=context));auth='Basic '+base64.b64encode((credential['username']+':'+credential['password']).encode()).decode()
 def api(path,body=None):
  assert path.startswith('/') and not path.startswith('//')
  req=urllib.request.Request('https://127.0.0.1:9200'+path,data=json.dumps(body).encode() if body is not None else None,headers={'Content-Type':'application/json','Authorization':auth})
  try:
   with opener.open(req,timeout=5) as r:
    raw=r.read(512001)
    if len(raw)>512000:raise ValueError('Native response exceeds observer budget')
    return json.loads(raw)
  except urllib.error.HTTPError as e:raise RuntimeError('Native observation API returned HTTP '+str(e.code)) from None
 out={'available':True,'observed_at':started,'method':'OpenSearch native Random Cut Forest','scope_count':cfg['scope_count'],'interval_seconds':300,'window_delay_seconds':120,'observer_interval_seconds':60,'stale_after_seconds':180,'detectors':[],'limits':['Anomaly grade is a behavioural deviation, not proof of compromise.','The configured scope is distinct from initialized entity-model coverage.','Sparse failed-login history is not a trained authentication-failure model. Existing Wazuh rules remain.']}
 for model in cfg['models']:
  ident=model['id'];assert re.fullmatch('[A-Za-z0-9_-]{8,100}',ident)
  row={'id':ident,'name':model['name'],'features':model['features']}
  try:
   job=api('/_plugins/_anomaly_detection/detectors/'+ident+'?job=true');profile=api('/_plugins/_anomaly_detection/detectors/'+ident+'/_profile?_all=true')
   body={'size':100,'query':{'bool':{'filter':[{'term':{'detector_id':ident}},{'range':{'data_end_time':{'gte':'now-30m'}}}]}},'sort':[{'data_end_time':{'order':'desc'}}],'_source':['data_start_time','data_end_time','execution_end_time','anomaly_grade','confidence','feature_data','entity','error']}
   results=api('/'+model['result_index']+'/_search',body);assert not results.get('timed_out') and not results.get('_shards',{}).get('failed')
   rows=[r['_source'] for r in results.get('hits',{}).get('hits',[])];state=summarize(profile,job,rows);row.update(state)
   row['initialized_models']=profile.get('model_count',len(profile['models']) if isinstance(profile.get('models'),list) else None)
   row['model_memory_bytes']=profile.get('total_size_in_bytes')
   row['recent_results']=[{k:r.get(k) for k in ['data_start_time','data_end_time','anomaly_grade','confidence','feature_data','entity','error']} for r in rows[:30]]
   if state.get('error_present'):
    e=str(profile.get('error') or (job.get('realtime_detection_task') or {}).get('error') or 'Native detector error');row['detail']=re.sub(r'https?://\S+|\b(?:\d{1,3}\.){3}\d{1,3}\b','[endpoint]',e)[:300]
   else:row['detail']='Learning is incomplete until current confidence-bearing results are available.' if row['state']=='initializing' else 'Read the observed feature values and related Wazuh events before deciding whether a deviation is expected.'
  except Exception as e:
   row.update(state='unavailable',error_present=True,detail=str(e) if isinstance(e,RuntimeError) else 'Native model observation failed',recent_results=[],anomalies=[]);out['available']=False
  out['detectors'].append(row)
 try:
  monitor=api('/_plugins/_alerting/monitors/'+cfg['monitor']);active=api('/_plugins/_alerting/monitors/alerts?monitorId='+cfg['monitor'])
  out['alert_monitor']={'available':True,'enabled':monitor.get('monitor',{}).get('enabled') is True,'states':{s:sum(a.get('state')==s for a in active.get('alerts',[])) for s in ['ACTIVE','ACKNOWLEDGED','COMPLETED','ERROR']},'actions':'Internal review only; no external notifications or automatic blocking'}
 except Exception:out['alert_monitor']={'available':False,'enabled':None,'error':'Native alert monitor observation failed'};out['available']=False
 out['collected_at']=time.time();STATE.mkdir(parents=True,exist_ok=True);p=STATE/'current.json';tmp=p.with_suffix('.pending')
 with tmp.open('w') as f:json.dump(out,f);f.flush();os.fsync(f.fileno())
 tmp.chmod(0o640);tmp.replace(p);fd=os.open(STATE,os.O_RDONLY|os.O_DIRECTORY)
 try:os.fsync(fd)
 finally:os.close(fd)
 print(json.dumps({'available':out['available'],'detector_states':[r['state'] for r in out['detectors']],'alert_monitor_available':out['alert_monitor']['available'],'duration_seconds':round(time.time()-started,2)}))
 return 0 if out['available'] else 1
if __name__=='__main__':raise SystemExit(main())
