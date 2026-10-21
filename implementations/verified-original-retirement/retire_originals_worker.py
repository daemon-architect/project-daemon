"""Retire only checkpoint-listed unencrypted originals after verified recovery; no force destroy."""
import json,pathlib,subprocess,sys,time,os,re
from truenas_api_client import Client
v=json.load(sys.stdin);B=pathlib.Path('/var/lib/daemon/arrakis-local-encryption');R=B/'retirement';R.mkdir(exist_ok=True,mode=0o700)
def cmd(*a):return subprocess.check_output(a,text=True,stderr=subprocess.PIPE,timeout=180).strip()
def call(n,*a):
 with Client(log_py_exceptions=False) as c:return c.call(n,*a)
def save(r):
 p=R/'receipt.tmp';p.write_text(json.dumps(r,indent=2));p.chmod(0o600);p.replace(R/'receipt.json')
d=json.loads((B/'cutover/private-checkpoint.json').read_text());plan=json.loads((B/'final-sync-plan.json').read_text());assert d['writes_released'] and d['state']=='PRODUCTION_ENCRYPTED_VERIFIED'
g=v['gate'];assert g['state']=='RECOVERY_METADATA_VERIFIED' and g['scheduled_recovery']['state']=='PASS' and 0<=time.time()-g['observed_at']<600
assert v['restore_verified'] and v['escrow_verified'];assert cmd('zpool','list','-H','-o','health','Datastore00')=='ONLINE'
rows=d['sources'];assert len(rows)==13
sources={x['source'] for x in rows};roots=sorted(x for x in sources if not any(x.startswith(y+'/') for y in sources if y!=x))
assert len(roots)==8 and all(x.startswith('Datastore00/') and not x.startswith('Datastore00/encrypted') for x in sources)
def exists(n):return subprocess.run(['zfs','list','-H',n],capture_output=True).returncode==0
remaining=[x for x in roots if exists(x)]
patterns=[re.compile(re.escape('/mnt/'+x)+r'(?=/|[\s"\x27,;)]|$)') for x in roots]
def refs(obj):return any(p.search(json.dumps(obj,default=str)) for p in patterns)
for method in ['sharing.nfs.query','sharing.smb.query','cronjob.query','user.query','rsynctask.query','cloudsync.query']:
 assert not any(refs(x) for x in call(method)),'Old-path consumer remains'
for method in ['replication.query','pool.snapshottask.query']:
 for x in call(method):
  text=json.dumps({k:a for k,a in x.items() if not (method=='pool.snapshottask.query' and k=='exclude')},default=str)
  assert not any(re.search(re.escape(s)+r'(?=/|@|\")',text) for s in roots),'Old dataset task remains'
for x in call('service.query'):
 if x['service'] in ['nfs','cifs']:assert x['state']=='RUNNING'
for x in rows:
 target=x['target'];assert target=='Datastore00/encrypted/'+x['source'].split('/',1)[1]
 props=dict(a.split('\t') for a in cmd('zfs','get','-Hp','-o','property,value','encryption,keystatus,mounted,readonly,receive_resume_token',target).splitlines())
 assert props['encryption']!='off' and props['keystatus']=='available' and props['mounted']=='yes' and props['readonly']=='off' and props['receive_resume_token']=='-'
 if exists(x['source']):
  assert cmd('zfs','get','-Hp','-o','value','readonly',x['source'])=='on'
  if int(cmd('zfs','get','-Hp','-o','value','written@'+plan['snapshot'],x['source']))!=0:
   assert cmd('zfs','diff','-FH',x['source']+'@'+plan['snapshot'])=='','Original files changed since acceptance'
for root in remaining:
 actual=set(cmd('zfs','list','-Hr','-t','filesystem,volume','-o','name',root).splitlines());assert actual<={s for s in sources if s==root or s.startswith(root+'/')}
for line in cmd('zfs','get','-H','-t','filesystem,volume','-o','value','origin').splitlines():
 assert not any(line.startswith(s+'@') or line.startswith(s+'/') for s in roots),'Dependent clone remains'
for proc in pathlib.Path('/proc').iterdir():
 if not proc.name.isdigit():continue
 for f in list((proc/'fd').glob('*'))+[proc/'cwd',proc/'root']:
  try:link=os.readlink(f)
  except OSError:continue
  assert not any(link=='/mnt/'+s or link.startswith('/mnt/'+s+'/') for s in roots),'Original path in use'
snapshot_tasks=call('pool.snapshottask.query')
if v['apply']:
 p=R/'snapshot-tasks-before.json'
 if not p.exists():p.write_text(json.dumps(snapshot_tasks,default=str));p.chmod(0o600)
allowed={'daemon-encryption-migration','daemon-encrypted-working'};holds={}
for root in remaining:
 snaps=cmd('zfs','list','-Hr','-t','snapshot','-o','name',root).splitlines();hs=[]
 if snaps:
  for line in cmd('zfs','holds','-H',*snaps).splitlines():
   a=line.split('\t');assert a[1] in allowed,'Unreviewed hold';hs.append((a[0],a[1]))
 holds[root]=hs
r={'started_at':time.time(),'apply':v['apply'],'state':'PREFLIGHT_PASS','root_count':len(roots),'remaining_roots':len(remaining),'hold_count':sum(map(len,holds.values())),'retired_roots':[],'production_touched':False,'independent_recovery_touched':False}
if not v['apply']:print(json.dumps(r));raise SystemExit()
save(r)
for root in remaining:
 assert cmd('zpool','list','-H','-o','health','Datastore00')=='ONLINE'
 assert time.time()-g['observed_at']<1800,'Recovery receipt too old; refresh before next batch'
 r['state']='RETIRING_ORIGINAL';r['current_root']=root;save(r)
 released=[]
 try:
  for snapshot,tag in holds[root]:cmd('zfs','release',tag,snapshot);released.append((snapshot,tag))
  cmd('zfs','destroy','-r',root)
 except Exception:
  for snapshot,tag in released:
   if exists(snapshot):subprocess.run(['zfs','hold',tag,snapshot],capture_output=True)
  r['state']='STOP_RETIREMENT';save(r);raise
 assert not exists(root)
 for task in call('pool.snapshottask.query'):
  exclusions=task.get('exclude',[]);updated=[e for e in exclusions if not (e==root or e.startswith(root+'/'))]
  if updated!=exclusions:call('pool.snapshottask.update',task['id'],{'exclude':updated})
 r['retired_roots'].append(root);r['remaining_roots']-=1;save(r)
 for x in rows:assert cmd('zfs','get','-Hp','-o','value','mounted',x['target'])=='yes'
r['state']='ORIGINALS_RETIRED';r['finished_at']=time.time();r.pop('current_root',None);save(r)
print(json.dumps({k:x for k,x in r.items() if k!='retired_roots'}))
