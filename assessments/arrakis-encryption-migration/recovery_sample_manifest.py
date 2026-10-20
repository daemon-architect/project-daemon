"""Create private bounded sample evidence; stdout must stay inside authorized transports."""
import pathlib,json,subprocess,hashlib,stat,os
from truenas_api_client import Client
B=pathlib.Path('/var/lib/daemon/arrakis-local-encryption');p=json.loads((B/'catchup-plan.json').read_text());accepted=json.loads((B/'acceptance-watcher.json').read_text());assert accepted['state']=='PASS_BOUNDED_ACCEPTANCE' and accepted['snapshot']==p['snapshot']
def aclhash(c,path):
 a=c.call('filesystem.getacl',str(path));return hashlib.sha256(json.dumps({k:a.get(k) for k in ['uid','gid','acltype','acl','aclflags']},sort_keys=True).encode()).hexdigest()
def signature(path,size):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for offset in sorted(set([0,max(0,size//2-524288),max(0,size-1048576)])):
   f.seek(offset);h.update(str(offset).encode());h.update(f.read(min(1048576,size-offset)))
 return h.hexdigest()
rows=[]
with Client(log_py_exceptions=False) as c:
 for row in p['datasets']:
  mp=subprocess.check_output(['zfs','get','-Hp','-o','value','mountpoint',row['source']],text=True).strip();base=pathlib.Path(mp)/'.zfs/snapshot'/p['snapshot'];c.call('filesystem.listdir',str(base));samples=[];seen=0;dev=base.stat().st_dev
  for parent,dirs,files in os.walk(base,followlinks=False):
   dirs[:]=[n for n in dirs if n!='.zfs' and not (pathlib.Path(parent)/n).is_symlink() and (pathlib.Path(parent)/n).stat().st_dev==dev]
   for name in files:
    seen+=1;f=pathlib.Path(parent)/name
    if f.is_symlink():continue
    st=f.stat()
    if not stat.S_ISREG(st.st_mode) or not st.st_size:continue
    samples.append({'relative':str(f.relative_to(base)),'size':st.st_size,'uid':st.st_uid,'gid':st.st_gid,'mode':stat.S_IMODE(st.st_mode),'digest':signature(f,st.st_size),'acl_digest':aclhash(c,f)})
    if len(samples)==3 or seen>=1000:break
   if len(samples)==3 or seen>=1000:break
  rows.append({'relative':row['source'].split('/',1)[1],'root_acl_digest':aclhash(c,base),'samples':samples})
print(json.dumps({'snapshot':p['snapshot'],'datasets':rows}))
