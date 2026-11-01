"""Correlate bounded indexed Phoenix receipts with locally published jobs."""
import json,re

def summarize(coverage,jobs,now):
 at=coverage.get('observed_at',0) or 0
 current=coverage.get('available') is True and not coverage.get('error') and -5<=now-at<=300
 bucket=coverage.get('aggregations',{}).get('phoenix_audit')
 current=current and isinstance(bucket,dict)
 def receipts_for(bucket_name,event_name):
  receipts={}
  for hit in coverage.get('aggregations',{}).get(bucket_name,{}).get('recent',{}).get('hits',{}).get('hits',[])[:25]:
   s=hit.get('_source',{});host=s.get('log',{}).get('syslog',{}).get('hostname') or s.get('host',{}).get('name')
   if host not in {'ctrl-01','ctrl-01.daemon.home.arpa'}:continue
   msg=s.get('message','')
   if not isinstance(msg,str) or len(msg)>8192:continue
   try:event=json.loads(msg[msg.index('{'):])
   except (ValueError,TypeError):continue
   outcomes={'accepted'} if event_name=='operation_request' else {'succeeded','failed','interrupted'}
   if not isinstance(event,dict) or event.get('service')!='Phoenix' or event.get('event_action')!=event_name or event.get('event_outcome') not in outcomes:continue
   rid=event.get('request_id');jid=event.get('job_id')
   if not isinstance(rid,str) or not re.fullmatch('[0-9a-f]{32}',rid) or not isinstance(jid,str) or not re.fullmatch('[0-9a-f]{32}',jid):continue
   receipts[(rid,jid)]=(event.get('operation_action'),s.get('@timestamp'),event.get('event_outcome'))
  return receipts
 receipts=receipts_for('phoenix_audit','operation_request');completions=receipts_for('phoenix_completion','operation_completion')
 rows=[]
 for job in sorted(jobs,key=lambda j:j.get('created_at',0),reverse=True)[:10]:
  ctx=job.get('request_context') or {};rid=ctx.get('request_id');jid=job.get('id');proof=receipts.get((rid,jid));matched=bool(proof and proof[0]==job.get('action'))
  done=completions.get((rid,jid));done_match=bool(done and done[0]==job.get('action') and done[2]==job.get('status'))
  rows.append({'job_id':jid,'request_id':rid,'action':job.get('action'),'vmid':job.get('vmid'),'job_status':job.get('status'),'requested_at':job.get('created_at'),
   'status':'unknown' if not current else 'verified' if matched else 'unattributed' if not rid else 'not observed',
   'indexed_at':proof[1] if matched else None,'completion_indexed_at':done[1] if done_match else None,'completion_status':'unknown' if not current or 'phoenix_completion' not in coverage.get('aggregations',{}) else 'verified' if done_match else 'not finished' if job.get('status') in ['queued','running','submitted'] else 'unattributed' if not rid else 'not observed'})
 return {'observed_at':at,'current':bool(current),'indexed_requests_24h':(bucket or {}).get('doc_count') if current else None,'sample_limit':25,'rows':rows,
  'scope':'Latest 10 local jobs compared with 25 recent request and 25 recent completion records from the last 24 hours. Not observed is not proof of delivery failure. Completion receipts match the worker outcome; they do not independently retest service functionality or establish Wazuh detection.'}
