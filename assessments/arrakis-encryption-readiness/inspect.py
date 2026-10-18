import sys,json,pathlib,concurrent.futures,time
sys.path.insert(0,'/home/operator/daemon-ops');import tls_logging as t
sys.path.insert(0,'/home/operator/daemon-ops/caladan-migration');import access
root=pathlib.Path(__file__).parent
code=r'''import subprocess,json,time

def call(name,*args):
 p=subprocess.run(['midclt','call',name]+[json.dumps(x) for x in args],capture_output=True,text=True,timeout=40)
 if p.returncode:return {'unavailable':True}
 try:return json.loads(p.stdout)
 except json.JSONDecodeError:return p.stdout.strip() if name=='system.version' else {'unavailable':True}
def val(x):return x.get('parsed',x.get('value')) if isinstance(x,dict) else x
out={'observed_at':time.time(),'version':call('system.version')}
d=call('pool.dataset.query');out['datasets']=[{k:val(x.get(k)) for k in ['id','type','used','available','referenced','logicalused','usedbysnapshots','quota','refquota','encrypted','locked','mountpoint','encryption_algorithm','key_format','recordsize','acltype']} for x in d] if isinstance(d,list) else d
p=call('pool.query');out['pools']=[{k:x.get(k) for k in ['name','status','healthy','warning','size','allocated','free','scan']} for x in p] if isinstance(p,list) else p
for method,key,fields in [('sharing.smb.query','smb',['name','path','enabled','purpose']),('sharing.nfs.query','nfs',['path','enabled']),('replication.query','replication',['id','name','direction','transport','source_datasets','target_dataset','recursive','enabled','state']),('pool.snapshottask.query','snapshot_tasks',['id','dataset','recursive','enabled','lifetime_value','lifetime_unit']),('pool.scrub.query','scrub_tasks',['id','pool_name','enabled','threshold'])]:
 d=call(method);out[key]=[{k:x.get(k) for k in fields if k!='state'} | ({'last_state':x.get('state',{}).get('state')} if isinstance(x.get('state'),dict) else {}) for x in d] if isinstance(d,list) else d
print(json.dumps(out))'''
code='import json,traceback\ntry:\n exec('+repr(code)+')\nexcept Exception as e:\n print(json.dumps({"error_type":type(e).__name__,"lines":[x.lineno for x in traceback.extract_tb(e.__traceback__)]}))'
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
 fs={'arrakis':ex.submit(t.host,'arrakis',code,timeout=180),'caladan':ex.submit(access.run,code,timeout=180)}
 for name,f in fs.items():
  try:
   d=f.result();(root/(name+'.json')).write_text(json.dumps(d,indent=2)+'\n');print(json.dumps({'host':name,**d}))
  except Exception as e:print(json.dumps({'host':name,'inspection_failed':type(e).__name__}))
