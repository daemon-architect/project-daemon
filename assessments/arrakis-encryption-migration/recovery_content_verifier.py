"""Wait for native refresh, then compare private source evidence. Never cut over."""
import pathlib,json,time,sys,os,subprocess,hashlib,stat
from truenas_api_client import Client
B=pathlib.Path(sys.argv[1]);os.umask(0o077);out={'state':'WAITING','started_at':time.time(),'datasets_verified':0,'samples_verified':0,'production_paths_changed':False}
def save():
 out['observed_at']=time.time();p=B/'content-acceptance.tmp';p.write_text(json.dumps(out,indent=2));p.replace(B/'content-acceptance.json')
def prop(d,k):return subprocess.check_output(['zfs','get','-Hp','-o','value',k,d],text=True,stderr=subprocess.PIPE,timeout=30).strip()
def aclhash(c,path):
 a=c.call('filesystem.getacl',str(path));return hashlib.sha256(json.dumps({k:a.get(k) for k in ['uid','gid','acltype','acl','aclflags']},sort_keys=True).encode()).hexdigest()
def signature(path,size):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for offset in sorted(set([0,max(0,size//2-524288),max(0,size-1048576)])):
   f.seek(offset);h.update(str(offset).encode());h.update(f.read(min(1048576,size-offset)))
 return h.hexdigest()
try:
 while time.time()-out['started_at']<12*3600:
  r=json.loads((B/'current.json').read_text())
  if r['state']=='PASS_SNAPSHOT_IDENTITY':break
  assert r['state'] in ['PREFLIGHT','REPLICATING'] and time.time()-r['observed_at']<180,'Refresh stopped or stale'
  save();time.sleep(30)
 else:raise TimeoutError('Recovery refresh exceeded verification deadline')
 expected=json.loads((B/'sample-manifest.json').read_text());assert expected['snapshot']==r['snapshot'];assert len(expected['datasets'])==13
 out['state']='VERIFYING';save()
 with Client(log_py_exceptions=False) as c:
  for row in expected['datasets']:
   ds='caladan/enterprise/arrakis-recovery/production/'+row['relative'];assert '..' not in pathlib.PurePosixPath(row['relative']).parts
   assert prop(ds,'readonly')=='on' and prop(ds,'encryption')!='off' and prop(ds,'keystatus')=='available'
   base=pathlib.Path(prop(ds,'mountpoint'))/'.zfs/snapshot'/expected['snapshot'];c.call('filesystem.listdir',str(base));assert aclhash(c,base)==row['root_acl_digest']
   for sample in row['samples']:
    f=base/sample['relative'];assert not f.is_symlink() and f.resolve().is_relative_to(base.resolve());s=f.stat()
    assert (s.st_size,s.st_uid,s.st_gid,stat.S_IMODE(s.st_mode))==(sample['size'],sample['uid'],sample['gid'],sample['mode'])
    assert signature(f,s.st_size)==sample['digest'] and aclhash(c,f)==sample['acl_digest']
    out['samples_verified']+=1
   out['datasets_verified']+=1;save()
 out['state']='PASS_BOUNDED_CONTENT';out['snapshot']=expected['snapshot']
except Exception as e:out.update(state='STOP',error_type=type(e).__name__)
finally:out['finished_at']=time.time();save()
