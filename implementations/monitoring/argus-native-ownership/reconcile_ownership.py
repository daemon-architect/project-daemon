#!/opt/saltstack/salt/bin/python3.10
"""Run only reviewed native administrative file states on an idle prepared host."""
import json,pathlib,os,time,sys,hashlib,stat,subprocess
import salt.client,salt.config,salt.utils.minion
sys.path.insert(0,str(pathlib.Path(__file__).parent))
import ownership_subset
B=pathlib.Path('/var/lib/daemon/argus-native-reconcile-20261028')
def write(name,value):
 p=B/name;n=p.with_suffix('.tmp');n.write_text(json.dumps(value));n.chmod(0o600);os.replace(n,p)
def snapshot():
 out={}
 for p in [pathlib.Path('/usr/sbin')]+list(pathlib.Path('/usr/sbin').rglob('*')):
  s=p.lstat();v={'mode':stat.S_IMODE(s.st_mode),'type':stat.S_IFMT(s.st_mode),'uid':s.st_uid,'gid':s.st_gid}
  if stat.S_ISREG(s.st_mode):
   fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
   with os.fdopen(fd,'rb') as f:
    digest=hashlib.sha256()
    for chunk in iter(lambda:f.read(1024*1024),b''):digest.update(chunk)
    v['sha256']=digest.hexdigest()
  elif stat.S_ISLNK(s.st_mode):v['target']=os.readlink(p)
  out[str(p)]=v
 return out
stage='preflight'
try:
 write('reconcile-progress.json',{'stage':stage,'observed_at':time.time()})
 o=salt.config.minion_config('/etc/salt/minion');deadline=time.monotonic()+180
 while any(j.get('fun','').startswith('state.') for j in salt.utils.minion.running(o)):
  if time.monotonic()>deadline:raise RuntimeError('Native state engine remained busy')
  time.sleep(3)
 low=json.loads((B/'overlay-compiled-lowstate-private.json').read_text());h,provenance=ownership_subset.build_high(low);write('ownership-highdata-private.json',h)
 before=snapshot();write('ownership-before-private.json',before)
 c=salt.client.Caller(mopts=o)
 stage='native_metadata_preview';write('reconcile-progress.json',{'stage':stage,'observed_at':time.time()})
 preview=c.cmd('state.high',h,test=True);write('ownership-preview-private.json',preview);paths=ownership_subset.validate_results(preview,len(h))
 # Reject any concurrent content, mode or path change between preview and apply.
 assert snapshot()==before,'Administrative files changed during preview'
 stage='native_metadata_apply';write('reconcile-progress.json',{'stage':stage,'observed_at':time.time()})
 applied=c.cmd('state.high',h,test=False);write('ownership-applied-private.json',applied);ownership_subset.validate_results(applied,len(h),applied=True)
 after=snapshot();assert set(before)==set(after),'Administrative path set changed'
 for p,v in before.items():
  assert {k:x for k,x in v.items() if k not in ['uid','gid']}=={k:x for k,x in after[p].items() if k not in ['uid','gid']},'Content, mode or type changed'
 changed=[p for p in before if (before[p]['uid'],before[p]['gid'])!=(after[p]['uid'],after[p]['gid'])]
 assert all(after[p]['uid']==0 and after[p]['gid']==0 for p in changed)
 r={'stage':'accepted','observed_at':time.time(),'native_file_states':len(h),'metadata_paths_changed':len(changed),'administrative_paths_verified':len(after),'content_modes_types_paths_unchanged':True,'all_states_successful':all(x.get('result') is True for x in applied.values()),'full_highstate_executed':False};write('reconcile-progress.json',r)
except Exception as e:
 write('reconcile-progress.json',{'stage':'failed','failed_stage':stage,'error_class':type(e).__name__,'observed_at':time.time()});sys.exit(1)
