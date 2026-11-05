"""Two bounded native RCF detectors for approved Enterprise agent IDs."""
import re,time,math
INDEX='wazuh-alerts-4.x-*'
PREFIX='opensearch-ad-plugin-result-daemon-enterprise-'

def specs(agent_ids):
 if not isinstance(agent_ids,list) or not 1<=len(agent_ids)<=64 or len(set(agent_ids))!=len(agent_ids) or any(not isinstance(x,str) or not re.fullmatch(r'\d{3,6}',x) for x in agent_ids):raise ValueError('Explicit unique Enterprise agent IDs required')
 base={'time_field':'timestamp','indices':[INDEX],'filter_query':{'terms':{'agent.id':sorted(agent_ids)}},'detection_interval':{'period':{'interval':5,'unit':'Minutes'}},'window_delay':{'period':{'interval':2,'unit':'Minutes'}},'shingle_size':8}
 def feature(name,agg,field):return {'feature_name':name,'feature_enabled':True,'aggregation_query':{name:{agg:{'field':field}}}}
 return [
  {**base,'name':'daemon-enterprise-host-activity','description':'Approved Enterprise hosts: unusual alert volume or average severity. Anomaly evidence requires review and is not proof of compromise.','category_field':['agent.name'],'result_index':PREFIX+'hosts','feature_attributes':[feature('alert_count','value_count','rule.id'),feature('mean_severity','avg','rule.level')]},
  {**base,'name':'daemon-enterprise-severity-shift','description':'Approved Enterprise event severity and rule diversity. Includes expected administration changes; correlate with source evidence.','result_index':PREFIX+'severity','feature_attributes':[feature('mean_severity','avg','rule.level'),feature('max_severity','max','rule.level'),feature('rule_diversity','cardinality','rule.id')]}
 ]

def summarize(profile,job,results,now=None):
 now=time.time() if now is None else now
 native=profile.get('state') or (profile.get('ad_task_profile') or {}).get('state') or 'UNVERIFIED'
 error=profile.get('error') or (job.get('realtime_detection_task') or {}).get('error')
 enabled=(job.get('anomaly_detector_job') or {}).get('enabled') is True
 rows=[r for r in results if isinstance(r,dict) and isinstance(r.get('data_end_time',r.get('execution_end_time',0)),(int,float)) and math.isfinite(r.get('data_end_time',r.get('execution_end_time',0)))]
 latest=max((r.get('data_end_time',r.get('execution_end_time',0)) for r in rows),default=0)/1000
 fresh=0<=now-latest<=1200 if latest else False
 confident=any(0<=now-r.get('data_end_time',r.get('execution_end_time',0))/1000<=1200 and isinstance(r.get('confidence'),(int,float)) and math.isfinite(r['confidence']) and r['confidence']>=.5 and isinstance(r.get('anomaly_grade'),(int,float)) and math.isfinite(r['anomaly_grade']) and 0<=r['anomaly_grade']<=1 and not r.get('error') for r in rows)
 state='failed' if error or native in ['FAILED','ERROR'] else 'stopped' if not enabled else 'initializing' if native in ['INIT','INITIALIZING','UNVERIFIED'] or not rows else 'stale' if not fresh else 'initializing' if not confident else 'running'
 anomalies=[]
 for r in rows:
  g=r.get('anomaly_grade');c=r.get('confidence');end=r.get('data_end_time',0)
  if isinstance(g,(int,float)) and isinstance(c,(int,float)) and math.isfinite(g) and math.isfinite(c) and 0.7<=g<=1 and 0.7<=c<=1 and not r.get('error') and 0<=now-end/1000<=1800:
   anomalies.append({'grade':g,'confidence':c,'data_end_time':end,'entity':r.get('entity',[]),'feature_data':r.get('feature_data',[])})
 return {'state':state,'native_state':native,'job_enabled':enabled,'latest_result_at':latest or None,'result_fresh':fresh,'anomalies':anomalies[:20],'error_present':bool(error),'interpretation':'A running model is not proof of complete coverage or absence of compromise. Missing results are not a clean verdict.'}
