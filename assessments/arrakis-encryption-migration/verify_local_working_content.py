"""Read-only bounded content and root ACL checks; operational paths stay local."""
import os,json,pathlib,subprocess,stat,hashlib,time,fcntl
from truenas_api_client import Client
B=pathlib.Path('/var/lib/daemon/arrakis-local-encryption')
os.umask(0o077);os.nice(15)
lock=(B/'verification.lock').open('w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
state=json.loads((B/'current.json').read_text());assert state['state']=='READY_FOR_LOCAL_CONTENT_VERIFICATION';plan_name=state.get('latest_snapshot_plan','plan.json');assert plan_name in ['plan.json','catchup-plan.json','final-sync-plan.json'];p=json.loads((B/plan_name).read_text());out={'state':'RUNNING','snapshot':p['snapshot'],'started_at':time.time(),'results':[],'production_paths_changed':False,'scope':'Snapshot identities, properties, root ACLs and up to three bounded file samples per filesystem; not a full content hash or application recovery test.'}
def save():
 out['observed_at']=time.time();f=B/'local-content-verification.tmp';f.write_text(json.dumps(out,indent=2));f.replace(B/'local-content-verification.json')
def run(*a):return subprocess.check_output(a,text=True,stderr=subprocess.PIPE,timeout=60).strip()
def prop(d,k):return run('zfs','get','-Hp','-o','value',k,d)
def acl(c,path):
 a=c.call('filesystem.getacl',str(path));return {k:a.get(k) for k in ['uid','gid','acltype','acl','aclflags']}
def signature(path,size):
 h=hashlib.sha256();total=0
 with path.open('rb') as f:
  for offset in sorted(set([0,max(0,size//2-524288),max(0,size-1048576)])):
   f.seek(offset);chunk=f.read(min(1048576,size-offset));h.update(str(offset).encode());h.update(chunk);total+=len(chunk)
 return h.digest(),total
save()
try:
 assert run('zpool','list','-H','-o','health',p['pool'])=='ONLINE'
 assert int(prop(p['pool'],'available'))>2*1024**4
 with Client(log_py_exceptions=False) as c:
  exports=c.call('sharing.nfs.query')+c.call('sharing.smb.query')
  for i,row in enumerate(p['datasets']):
   s,d=row['source'],row['target'];snap=p['snapshot'];mounted_here=False
   r={'dataset_number':i+1,'state':'CHECKING','samples':0,'sample_bytes_per_side':0}
   out['results'].append(r);save()
   try:
    assert prop(s+'@'+snap,'guid')==prop(d+'@'+snap,'guid')
    assert prop(d,'readonly')=='on' and prop(d,'encryptionroot')==p['parent'] and prop(d,'keystatus')=='available'
    assert prop(d,'receive_resume_token')=='-'
    r['snapshot_identity_and_safety']=True
    dp=pathlib.Path(prop(d,'mountpoint'));sp=pathlib.Path(prop(s,'mountpoint'))
    assert str(dp).startswith('/mnt/'+p['parent']+'/')
    for e in exports:
     for ep in ([e['path']] if e.get('path') else e.get('paths',[])):
      assert not (str(dp)==ep or str(dp).startswith(ep.rstrip('/')+'/')),'Staging exposed by share'
    if prop(d,'mounted')=='no':run('zfs','mount',d);mounted_here=True
    sb=sp/'.zfs/snapshot'/snap;db=dp/'.zfs/snapshot'/snap
    # Native directory access activates snapshot paths without changing their data.
    c.call('filesystem.listdir',str(sb));c.call('filesystem.listdir',str(db))
    assert acl(c,sb)==acl(c,db),'Snapshot root ACL mismatch'
    r['root_acl_matches']=True;examined=0;complete=True
    def failed_walk(e):raise RuntimeError('Snapshot traversal failed')
    rootdev=sb.stat().st_dev
    for parent,dirs,files in os.walk(sb,followlinks=False,onerror=failed_walk):
     dirs[:]=[n for n in dirs if n!='.zfs' and not (pathlib.Path(parent)/n).is_symlink() and (pathlib.Path(parent)/n).stat().st_dev==rootdev]
     for name in files:
      examined+=1;a=pathlib.Path(parent)/name
      if a.is_symlink():continue
      st=a.stat()
      if not stat.S_ISREG(st.st_mode) or st.st_size==0:continue
      b=db/a.relative_to(sb);assert not b.is_symlink();bt=b.stat()
      assert (st.st_size,st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode))==(bt.st_size,bt.st_uid,bt.st_gid,stat.S_IMODE(bt.st_mode)),'File metadata mismatch'
      ah,n=signature(a,st.st_size);bh,_=signature(b,bt.st_size);assert ah==bh,'Content sample mismatch'
      assert acl(c,a)==acl(c,b),'Sample ACL mismatch'
      r['samples']+=1;r['sample_bytes_per_side']+=n
      if r['samples']>=3 or examined>=1000:complete=False;break
     if r['samples']>=3 or examined>=1000:break
    r.update(state='PASS' if r['samples'] else 'NO_NONEMPTY_SAMPLE',entries_examined=examined,traversal_complete=complete)
   finally:
    if mounted_here:run('zfs','unmount',d)
    r['destination_unmounted']=prop(d,'mounted')=='no';save()
 out['state']='PASS_BOUNDED_CHECKS' if all(r['state']=='PASS' for r in out['results']) else 'REVIEW_EMPTY_OR_UNSAMPLED_DATASETS'
except Exception as e:
 out.update(state='STOP',error_type=type(e).__name__)
finally:
 out['finished_at']=time.time();save()
