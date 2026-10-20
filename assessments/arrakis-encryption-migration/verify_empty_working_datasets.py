"""Verify empty/container snapshot structure; preserve original sampling receipt."""
import pathlib,json,subprocess,stat,os,time
from truenas_api_client import Client
B=pathlib.Path('/var/lib/daemon/arrakis-local-encryption');state=json.loads((B/'current.json').read_text());assert state['state']=='READY_FOR_LOCAL_CONTENT_VERIFICATION';plan_name=state.get('latest_snapshot_plan','plan.json');assert plan_name in ['plan.json','catchup-plan.json','final-sync-plan.json'];p=json.loads((B/plan_name).read_text());prior=json.loads((B/'local-content-verification.json').read_text());results=[];assert prior.get('snapshot')==p['snapshot']
def run(*a):return subprocess.check_output(a,text=True,stderr=subprocess.PIPE,timeout=60).strip()
def prop(d,k):return run('zfs','get','-Hp','-o','value',k,d)
def structure(c,base):
 rows=[]
 def visit(path):
  assert len(rows)<10000,'Structure exceeds bounded verification'
  st=path.lstat();r={'relative':str(path.relative_to(base)),'uid':st.st_uid,'gid':st.st_gid,'mode':st.st_mode}
  if stat.S_ISLNK(st.st_mode):r['link']=os.readlink(path)
  else:
   a=c.call('filesystem.getacl',str(path));r['acl']={k:a.get(k) for k in ['uid','gid','acltype','acl','aclflags']}
   if stat.S_ISREG(st.st_mode):assert st.st_size==0,'Nonempty file needs content check';r['size']=0
   else:assert stat.S_ISDIR(st.st_mode),'Unexpected special file'
  rows.append(r)
  if stat.S_ISDIR(st.st_mode):
   for ch in sorted(path.iterdir()):
    if ch.name!='.zfs':visit(ch)
 visit(base);return rows
out={'state':'RUNNING','snapshot':p['snapshot'],'started_at':time.time(),'results':results,'production_paths_changed':False}
try:
 with Client(log_py_exceptions=False) as c:
  for old in prior['results']:
   if old['state']!='NO_NONEMPTY_SAMPLE':continue
   row=p['datasets'][old['dataset_number']-1];s,d=row['source'],row['target'];assert prop(d,'readonly')=='on' and prop(d,'mounted')=='no'
   assert prop(s+'@'+p['snapshot'],'guid')==prop(d+'@'+p['snapshot'],'guid')
   run('zfs','mount',d)
   try:
    a=pathlib.Path(prop(s,'mountpoint'))/'.zfs/snapshot'/p['snapshot'];b=pathlib.Path(prop(d,'mountpoint'))/'.zfs/snapshot'/p['snapshot'];c.call('filesystem.listdir',str(a));c.call('filesystem.listdir',str(b))
    aa,bb=structure(c,a),structure(c,b);assert aa==bb,'Empty/container structure differs'
    results.append({'dataset_number':old['dataset_number'],'state':'PASS_EMPTY_STRUCTURE','entries':len(aa)})
   finally:run('zfs','unmount',d)
 out['state']='PASS'
except Exception as e:out.update(state='STOP',error_type=type(e).__name__)
out['finished_at']=time.time();(B/'empty-structure-verification.json').write_text(json.dumps(out,indent=2));print(json.dumps(out))
