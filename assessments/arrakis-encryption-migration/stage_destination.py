import sys,json,pathlib,time
sys.path.insert(0,'/home/operator/daemon-ops/caladan-migration');import access
root=pathlib.Path(__file__).parent
check=json.loads((root/'caladan-key-verification.json').read_text());assert all(x['valid_key'] for x in check['checks'])
code=r'''import json,time
from truenas_api_client import Client
name='caladan/enterprise/arrakis-recovery'
with Client(log_py_exceptions=False) as c:
 pool=c.call('pool.query',[['name','=','caladan']])[0];assert pool['healthy'] and pool['status']=='ONLINE'
 parent=c.call('pool.dataset.query',[['id','=','caladan/enterprise']])[0];assert parent['encrypted'] and not parent['locked'];assert int(parent['available']['parsed'])>20*1024**4
 items=c.call('pool.dataset.query',[['id','=',name]])
 created=False
 if not items:
  d=c.call('pool.dataset.create',{'name':name,'type':'FILESYSTEM','inherit_encryption':True,'quota':18*1024**4,'compression':'LZ4','atime':'OFF','sync':'STANDARD','deduplication':'OFF','exec':'OFF','readonly':'ON','recordsize':'1M','acltype':'POSIX'});created=True
 d=c.call('pool.dataset.query',[['id','=',name]])[0];assert d['encrypted'] and not d['locked'];assert d['readonly']['value']=='ON';assert int(d['quota']['parsed'])==18*1024**4
 shares=c.call('sharing.smb.query')+c.call('sharing.nfs.query');assert not any(x.get('path','').startswith('/mnt/'+name) for x in shares)
 print(json.dumps({'observed_at':time.time(),'dataset':name,'created':created,'encrypted':d['encrypted'],'locked':d['locked'],'readonly':True,'quota_bytes':18*1024**4,'shared':False,'data_copy_started':False,'retention_review_required_before_copy':True}))
'''
try:
 r=access.run(code,timeout=60);(root/'destination.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
except Exception as e:print(json.dumps({'staging_failed':type(e).__name__}));sys.exit(1)
