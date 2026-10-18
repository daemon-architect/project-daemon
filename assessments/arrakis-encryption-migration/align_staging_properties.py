"""Align staging-parent defaults; do not rewrite file ACLs or change production shares."""
import sys,json,time
from pathlib import Path
sys.path.insert(0,'/home/operator/daemon-ops/caladan-migration');import access
worker=r'''import subprocess,json,pathlib,time
from truenas_api_client import Client
parent='caladan/enterprise/arrakis-recovery/production'
props=['acltype','aclinherit','recordsize']
def run(*args):return subprocess.check_output(args,text=True,stderr=subprocess.PIPE,timeout=30).strip()
with Client(log_py_exceptions=False) as c:
 pool=c.call('pool.query',[['name','=','caladan']])[0];assert pool['healthy'] and pool['status']=='ONLINE'
 ds=c.call('pool.dataset.query',[['id','=',parent]])[0];assert ds['encrypted'] and not ds['locked']
 before=run('zfs','get','-H','-p','-o','property,value,source',','.join(props),parent)
 cp=pathlib.Path('/mnt/caladan/enterprise/operations/arrakis-migration/staging-properties-before.json')
 assert not cp.exists(),'Existing checkpoint: inspect rather than repeat'
 cp.write_text(json.dumps({'dataset':parent,'before':[x.split('\t') for x in before.splitlines()],'observed_at':time.time()}));cp.chmod(0o600)
 # Only change inherited defaults in the dedicated, unshared migration subtree.
 # Explicit child properties remain authoritative. No chmod/setacl or file rewrite.
 run('zfs','set','acltype=nfsv4','aclinherit=passthrough','recordsize=128K',parent)
 after=run('zfs','get','-H','-p','-o','property,value,source',','.join(props),parent)
 result={'parent':parent,'properties':[x.split('\t') for x in after.splitlines()],'checkpoint':str(cp),'file_acls_rewritten':False,'source_modified':False,'observed_at':time.time()}
 p=pathlib.Path(RESULT);p.write_text(json.dumps(result));p.chmod(0o644)
'''
code=access.PRE+'\nworker='+repr(worker)+'\n'+r'''
import pathlib,tempfile,hashlib,shlex
stage=pathlib.Path(tempfile.mkdtemp(prefix='migration-property-alignment-'));p=stage/'worker.py';s=worker.replace('RESULT',repr(str(stage/'result.json')));p.write_text(s)
command='python3 -c '+shlex.quote("import pathlib,hashlib; p=pathlib.Path("+repr(str(p))+"); b=p.read_bytes(); assert hashlib.sha256(b).hexdigest()=="+repr(hashlib.sha256(s.encode()).hexdigest())+";exec(compile(b,str(p),'exec'))")
j=call('cronjob.create',{'user':'root','command':command,'description':'Align migration staging inherited properties once','enabled':False,'stdout':False,'stderr':False});job=call('cronjob.run',j['id']);print(json.dumps({'stage':str(stage),'cron':j['id'],'job':job}))
'''
v=access.run(code)
for _ in range(20):
 time.sleep(2)
 r=access.run(access.PRE+'\nj=call("core.get_jobs",[["id","=",'+str(v['job'])+']])[0];print(json.dumps({"state":j["state"]}))')
 if r['state'] not in ['RUNNING','WAITING']:break
assert r['state']=='SUCCESS',r
r=access.run('import pathlib;print(pathlib.Path('+repr(v['stage']+'/result.json')+').read_text())')
Path(__file__).with_name('staging-property-alignment.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
access.run(access.PRE+'\nimport pathlib\ncall("cronjob.delete",'+str(v['cron'])+');p=pathlib.Path('+repr(v['stage'])+');[(p/n).unlink() for n in ["worker.py","result.json"]];p.rmdir();print("{}")')
