"""Read-only package-count consistency. Counts alone do not prove identical contents."""
import json,ssl,time,urllib.request

def assign(agents,counts,observed_at,available):
 for agent in agents:
  inventory=agent.setdefault('inventory',{})
  inventory.update(index_available=available,index_observed_at=observed_at,indexed_package_count=None,index_count_match=None)
  if available:
   indexed=counts.get(agent['id'],0)
   inventory['indexed_package_count']=indexed
   if inventory.get('available') and isinstance(inventory.get('package_count'),int):
    inventory['index_count_match']=inventory['package_count']==indexed

def enrich(agents):
 observed=time.time()
 try:
  context=ssl.create_default_context(cafile='/etc/wazuh-indexer/certs/root-ca.pem')
  # Fixed local endpoint. Validate its CA; the installed certificate uses the appliance name.
  context.check_hostname=False
  context.load_cert_chain('/etc/wazuh-indexer/certs/admin.pem','/etc/wazuh-indexer/certs/admin-key.pem')
  query={'size':0,'timeout':'5s','aggs':{'agents':{'terms':{'field':'agent.id','size':1000}}}}
  request=urllib.request.Request('https://localhost:9200/wazuh-states-inventory-packages-*/_search',data=json.dumps(query).encode(),headers={'Content-Type':'application/json'})
  with urllib.request.urlopen(request,context=context,timeout=7) as response:data=json.load(response)
  aggregation=data['aggregations']['agents']
  assert not data.get('timed_out') and data['_shards']['failed']==0
  assert aggregation.get('sum_other_doc_count',0)==0
  assert aggregation.get('doc_count_error_upper_bound',0)==0
  counts={str(x['key']):int(x['doc_count']) for x in aggregation['buckets']}
  assign(agents,counts,observed,True)
 except Exception:assign(agents,{},observed,False)
