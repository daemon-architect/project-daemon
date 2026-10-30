"""Refresh only three signed, structurally constrained TLS templates."""
import json,pathlib,urllib.request,time,tempfile,subprocess,hashlib,fcntl,os,re,yaml
import sys
sys.path.insert(0,'/usr/local/lib/daemon')
from template_scope import select_template
BASE=pathlib.Path('/opt/daemon/phoenix-tools');ROOT=pathlib.Path('/var/lib/phoenix-tools');NAMES=('deprecated-tls','expired-ssl','weak-cipher-suites')
state={'started_at':time.time(),'state':'checking'}
def save():
 p=BASE/'maintenance-current.tmp';p.write_text(json.dumps(state));p.chmod(0o644);p.replace(BASE/'maintenance-current.json')
def get(url):
 with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Project-DAEMON-scanner-maintenance'}),timeout=30) as r:
  b=r.read(1024*1024+1);assert len(b)<=1024*1024;return b

def validate(name,text):
 d=yaml.safe_load(text);assert isinstance(d,dict) and set(d)<={'id','info','ssl'} and d['id']==name and 1<=len(d['ssl'])<=4
 for p in d['ssl']:
  assert set(p)<={'address','min_version','max_version','matchers','extractors'} and p['address']=='{{Host}}:{{Port}}'
  for k in ['min_version','max_version']:
   if k in p:assert p[k] in ['ssl30','tls10','tls11','tls12','tls13']
  for x in p.get('matchers',[])+p.get('extractors',[]):
   assert set(x)<={'type','name','part','words','condition','dsl','json','kval'}
   assert x['type'] in ['json','kval','dsl','word']
   if 'part' in x:assert x['part']=='cipher'
   for w in x.get('words',[]):assert re.fullmatch(r'TLS_[A-Z0-9_]+',w)
   for w in x.get('dsl',[]):assert w in ['expired == true','tls_version, cipher']
   for w in x.get('json',[]):assert w.strip()=='.tls_version'
   for w in x.get('kval',[]):assert w=='not_after'
 return d

def main():
 save()
 with (ROOT/'worker.lock').open('a') as lock:
  try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:state.update(state='deferred',reason='Inspection running; retained approved templates');save();return
  try:
   commit=json.loads(get('https://api.github.com/repos/projectdiscovery/nuclei-templates/commits/main'))['sha'];assert re.fullmatch('[a-f0-9]{40}',commit)
   with tempfile.TemporaryDirectory(dir=ROOT/'scratch') as tmp:
    os.chmod(tmp,0o755);records=[];retained=[]
    previous_review=json.loads((BASE/'templates/review.json').read_text())
    for name in NAMES:
     candidate=get('https://raw.githubusercontent.com/projectdiscovery/nuclei-templates/'+commit+'/ssl/'+name+'.yaml').decode()
     prior=BASE/'templates'/(name+'.yaml')
     text,scope=select_template(name,candidate,prior.read_text() if prior.exists() else None,previous_review,validate)
     if scope['retained']:retained.append({'name':name,'source_commit':scope['source_commit'],'reason':scope['reason']})
     p=pathlib.Path(tmp)/(name+'.yaml');p.write_text(text);p.chmod(0o644)
     records.append({'name':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'source_commit':scope['source_commit'] or commit,'upstream_current':not scope['retained']})
    args=['runuser','-u','phoenix-scanner','--','env','HOME='+str(ROOT/'engine-home'),'DISABLE_NUCLEI_TEMPLATES_PUBLIC_DOWNLOAD=true',str(BASE/'engines/nuclei'),'-dut','-duc','-ni','-no-stdin','-timeout','1','-retries','0','-u','https://127.0.0.1:9']
    for name in NAMES:args+=['-t',str(pathlib.Path(tmp)/(name+'.yaml'))]
    result=subprocess.run(args,capture_output=True,text=True,timeout=25,cwd=BASE)
    assert result.returncode==0 and 'Executing 3 signed templates from projectdiscovery/nuclei-templates' in result.stderr+result.stdout,'Publisher signature acceptance failed'
    for name in NAMES:
     p=BASE/'templates'/(name+'.yaml');t=p.with_suffix('.new');t.write_bytes((pathlib.Path(tmp)/p.name).read_bytes());t.chmod(0o644);t.replace(p)
    (BASE/'templates/review.json').write_text(json.dumps({'commit':commit,'files':records,'verified_at':time.time(),'runtime_signature_check':True,'policy_retained_templates':retained}))
   versions={}
   for name,repo in [('nuclei','projectdiscovery/nuclei'),('trivy','aquasecurity/trivy')]:versions[name]=json.loads(get('https://api.github.com/repos/'+repo+'/releases/latest'))['tag_name']
   state.update(state='healthy',completed_at=time.time(),templates_commit=commit,template_count=3,upstream_versions=versions,policy_retained_templates=retained,protocol_scope='Approved TLS-only checks; new protocol behavior is not adopted automatically',engine_policy='Binary changes require artifact review and acceptance; template and database updates are automatic.');save()
  except Exception as e:state.update(state='failed',error=type(e).__name__,completed_at=time.time());save();raise
if __name__=='__main__':main()
