#!/usr/bin/python3
"""Native permission and RCF proof in disposable indices outside live source patterns."""
import json,time,uuid,hashlib
import setup as s

def main():
 state=json.loads(s.STATE.read_text());assert state['complete']
 owner=json.loads((s.BASE/'owner.json').read_text());reader=json.loads((s.BASE/'observer.json').read_text())
 tag=uuid.uuid4().hex;names=['daemon-anomaly-scope-proof-'+tag,'daemon-anomaly-proof-'+tag];created=[];out={'scope_proof':False,'readonly_source_denied':False,'preview_spike_detected':False,'fixtures_removed':False}
 role=s.ROLE_PREFIX+'owner';_,prior=s.api('GET','/_plugins/_security/api/roles/'+role);prior={k:prior[role].get(k,[]) for k in ['cluster_permissions','index_permissions','tenant_permissions']};temporary=json.loads(json.dumps(prior));assert temporary['index_permissions'][0]['index_patterns']==['wazuh-alerts-4.x-*'];temporary['index_permissions'][0]['index_patterns'].append(names[0])
 def put(name,properties):
  assert name in names
  s.api('PUT','/'+name,{'settings':{'index.hidden':name.startswith('daemon-anomaly-proof-'),'number_of_shards':1,'number_of_replicas':0},'mappings':{'_meta':{'owner':'daemon-anomaly-acceptance','nonce':tag},'properties':properties}});created.append(name)
 def docs(name,rows):
  for n,row in enumerate(rows):s.api('PUT','/'+name+'/_doc/'+str(n),row)
  s.api('POST','/'+name+'/_refresh')
 try:
  s.api('PUT','/_plugins/_security/api/roles/'+role,temporary)
  put(names[0],{'agent':{'properties':{'id':{'type':'keyword'}}}})
  docs(names[0],[{'agent':{'id':state['agent_ids'][0]}},{'agent':{'id':'999999'}}])
  _,v=s.api('POST','/'+names[0]+'/_search',{'size':2,'track_total_hits':True,'query':{'match_all':{}}},owner)
  out['owner_returned_fixture_documents']=len(v['hits']['hits']);out['owner_returns_excluded_agent']=any(h['_source']['agent']['id'] not in state['agent_ids'] for h in v['hits']['hits']);out['owner_visible_fixture_documents']=v['hits']['total']['value'];assert out['owner_visible_fixture_documents']==1,'Owner DLS does not restrict fixture scope';out['scope_proof']=True
  assert s.api('POST','/'+names[0]+'/_search',{'size':0},reader,allow=(403,))[0]==403;out['readonly_source_denied']=True
  put(names[1],{'timestamp':{'type':'date'},'value':{'type':'double'}})
  end=int(time.time()//300*300)*1000;start=end-500*300000
  rows=[{'timestamp':start+i*300000+1000,'value':100+(i%7) if i<490 else 10000} for i in range(500)]
  # One bounded bulk request; the admin TLS identity never leaves this machine.
  import urllib.request,ssl
  c=ssl.create_default_context(cafile='/etc/wazuh-indexer/certs/root-ca.pem');c.load_cert_chain('/etc/wazuh-indexer/certs/admin.pem','/etc/wazuh-indexer/certs/admin-key.pem')
  blob=''.join(json.dumps({'index':{'_index':names[1],'_id':str(i)}})+'\n'+json.dumps(r)+'\n' for i,r in enumerate(rows))
  opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPSHandler(context=c))
  req=urllib.request.Request('https://127.0.0.1:9200/_bulk?refresh=true',data=blob.encode(),headers={'Content-Type':'application/x-ndjson'})
  with opener.open(req,timeout=30) as r:b=json.load(r)
  assert not b.get('errors'),'Fixture indexing failed'
  detector={'name':'daemon-disposable-rcf-proof','time_field':'timestamp','indices':[names[1]],'feature_attributes':[{'feature_name':'value','feature_enabled':True,'aggregation_query':{'value':{'avg':{'field':'value'}}}}],'filter_query':{'match_all':{}},'detection_interval':{'period':{'interval':5,'unit':'Minutes'}},'window_delay':{'period':{'interval':0,'unit':'Minutes'}},'shingle_size':8}
  _,v=s.api('POST','/_plugins/_anomaly_detection/detectors/_preview',{'period_start':start,'period_end':end,'detector':detector})
  results=v.get('anomaly_result',[]);hits=[r for r in results if (r.get('anomaly_grade') or 0)>=.7 and (r.get('confidence') or 0)>=.7 and r.get('data_end_time',0)>=start+490*300000]
  out.update(preview_result_count=len(results),preview_spike_detected=bool(hits),confident_spike_windows=len(hits),max_grade=max((r.get('anomaly_grade',0) for r in results),default=0),max_confidence=max((r.get('confidence',0) for r in results),default=0))
  assert hits,'Native preview did not identify seeded deviation'
 finally:
  s.api('PUT','/_plugins/_security/api/roles/'+role,prior);out['temporary_role_grant_removed']=True
  for name in created:
   _,mapping=s.api('GET','/'+name+'/_mapping');assert mapping[name]['mappings']['_meta']=={'owner':'daemon-anomaly-acceptance','nonce':tag},'Fixture ownership changed; do not delete'
   s.api('DELETE','/'+name)
  out['fixtures_removed']=True;out['fixture_indices_removed']=len(created)
  print(json.dumps(out))
if __name__=='__main__':main()
