#!/usr/bin/python3
"""Bounded owned-result retention, with a fresh failure receipt on every error."""
import pathlib,os,json,ssl,urllib.request,base64,time,re
BASE=pathlib.Path('/usr/local/libexec/daemon-wazuh-anomaly')
STATE=pathlib.Path('/var/lib/daemon-wazuh-anomaly-retention')
INDICES=('opensearch-ad-plugin-result-daemon-enterprise-hosts','opensearch-ad-plugin-result-daemon-enterprise-severity')

def request_for(model,headers):
 index=model['result_index'];assert index in INDICES;assert re.fullmatch('[A-Za-z0-9_-]{8,100}',model['id'])
 query={'query':{'bool':{'filter':[{'term':{'detector_id':model['id']}},{'range':{'data_end_time':{'lt':'now-30d'}}}], 'must_not':[{'bool':{'filter':[{'range':{'anomaly_grade':{'gte':.7}}},{'range':{'confidence':{'gte':.7}}}]}}]}}}
 return urllib.request.Request('https://127.0.0.1:9200/'+index+'*/_delete_by_query?conflicts=proceed&requests_per_second=25&max_docs=10000',data=json.dumps(query).encode(),headers=headers)

def write_receipt(state,out):
 state.mkdir(parents=True,exist_ok=True);p=state/'current.json';t=p.with_suffix('.pending')
 with t.open('w') as f:json.dump(out,f);f.flush();os.fsync(f.fileno())
 t.chmod(0o640);t.replace(p);fd=os.open(state,os.O_RDONLY|os.O_DIRECTORY)
 try:os.fsync(fd)
 finally:os.close(fd)

def execute(cfg,opener,headers,state=STATE,now=None):
 out={'available':False,'observed_at':time.time() if now is None else now,'retention_days':30,'deleted':0,'sources':[]}
 try:
  models=cfg['models'];assert len(models)==2 and {m['result_index'] for m in models}==set(INDICES)
  for model in models:
   req=request_for(model,headers)
   with opener.open(req,timeout=45) as r:
    raw=r.read(512001);assert len(raw)<=512000,'Retention response exceeds bound';d=json.loads(raw)
   assert not d.get('timed_out') and not d.get('failures'),'Incomplete owned-result retention'
   deleted=d.get('deleted');assert type(deleted) is int and 0<=deleted<=10000
   out['deleted']+=deleted;out['sources'].append({'index':model['result_index'],'deleted':deleted,'version_conflicts':d.get('version_conflicts',0)})
  out['available']=True
 except Exception as e:out['error']='Owned-result retention failed: '+type(e).__name__
 write_receipt(state,out);return out

def main():
 # Bootstrap failures also overwrite an earlier success with an explicit failure.
 try:
  cfg=json.loads((BASE/'models.json').read_text());root=pathlib.Path(os.environ['CREDENTIALS_DIRECTORY']);credential=json.loads((root/'indexer').read_text());assert credential['username']=='daemon-anomaly-retention'
  context=ssl.create_default_context(cafile=str(root/'ca'));opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPSHandler(context=context));headers={'Content-Type':'application/json','Authorization':'Basic '+base64.b64encode((credential['username']+':'+credential['password']).encode()).decode()}
  out=execute(cfg,opener,headers)
 except Exception as e:
  out={'available':False,'observed_at':time.time(),'retention_days':30,'deleted':0,'sources':[],'error':'Retention bootstrap failed: '+type(e).__name__};write_receipt(STATE,out)
 print(json.dumps({'available':out['available'],'deleted':out['deleted'],'retention_days':30,'owned_source_patterns':len(out['sources'])}));return 0 if out['available'] else 1
if __name__=='__main__':raise SystemExit(main())
