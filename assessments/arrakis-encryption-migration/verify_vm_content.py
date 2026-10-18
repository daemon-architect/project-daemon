"""Verify one bounded, complete VM file across immutable source/destination snapshots."""
import sys,json,time,hashlib
from pathlib import Path
sys.path.insert(0,'/home/operator/daemon-ops');import tls_logging as t
sys.path.insert(0,'/home/operator/daemon-ops/caladan-migration');import access
root=Path(__file__).parent
source=t.host('arrakis',r'''import pathlib,hashlib,json,os,stat
os.nice(15)
base=pathlib.Path('/mnt/Datastore00/VM/.zfs/snapshot/migration-encryption-20261018T135052Z')
with os.scandir(base) as entries:next(entries,None)
files=[p for p in base.rglob('*') if p.suffix in ['.raw','.qcow2','.vmdk'] and p.is_file() and not p.is_symlink() and 1024**2<=p.stat().st_size<=512*1024**2]
assert files,'No bounded VM disk sample found'
p=max(files,key=lambda x:x.stat().st_size);before=p.stat();h=hashlib.sha256()
with p.open('rb') as f:
 for b in iter(lambda:f.read(4*1024**2),b''):h.update(b)
after=p.stat();assert (before.st_size,before.st_mtime_ns)==(after.st_size,after.st_mtime_ns)
print(json.dumps({'relative_path':str(p.relative_to(base)),'size':before.st_size,'sha256':h.hexdigest(),'uid':before.st_uid,'gid':before.st_gid,'mode':stat.S_IMODE(before.st_mode)}))
''',timeout=120)
worker=r'''import pathlib,json,hashlib,os,stat,time
from truenas_api_client import Client
os.nice(15);expected=EXPECTED
base=pathlib.Path('/mnt/caladan/enterprise/arrakis-recovery/production/VM/.zfs/snapshot/migration-encryption-20261018T135052Z')
with Client(log_py_exceptions=False) as c:
 t=c.call('replication.query',[['id','=',5]])[0];assert t['state']['state']=='FINISHED'
with os.scandir(base) as entries:next(entries,None)
p=base/expected['relative_path'];assert p.resolve().is_relative_to(base.resolve()) and not p.is_symlink()
s=p.stat();assert s.st_size==expected['size'] and s.st_size<=512*1024**2
h=hashlib.sha256()
with p.open('rb') as f:
 for b in iter(lambda:f.read(4*1024**2),b''):h.update(b)
r={'observed_at':time.time(),'dataset':'VM','sample_count':1,'sample_size_bytes':s.st_size,'whole_file_sha256_matches':h.hexdigest()==expected['sha256'],'ownership_matches':(s.st_uid,s.st_gid)==(expected['uid'],expected['gid']),'mode_matches':stat.S_IMODE(s.st_mode)==expected['mode'],'scope':'One complete bounded VM disk image in the immutable migration snapshot; not a full dataset or application restore test.'}
f=pathlib.Path(RESULT);f.write_text(json.dumps(r));f.chmod(0o644)
'''.replace('EXPECTED',repr(source))
code=access.PRE+'\nworker='+repr(worker)+'\n'+r'''
import pathlib,tempfile,hashlib,shlex
stage=pathlib.Path(tempfile.mkdtemp(prefix='migration-content-check-'));p=stage/'worker.py';s=worker.replace('RESULT',repr(str(stage/'result.json')));p.write_text(s)
command='python3 -c '+shlex.quote("import pathlib,hashlib; p=pathlib.Path("+repr(str(p))+"); b=p.read_bytes(); assert hashlib.sha256(b).hexdigest()=="+repr(hashlib.sha256(s.encode()).hexdigest())+";exec(compile(b,str(p),'exec'))")
j=call('cronjob.create',{'user':'root','command':command,'description':'Read-only VM migration content verification once','enabled':False,'stdout':False,'stderr':False});job=call('cronjob.run',j['id']);print(json.dumps({'stage':str(stage),'cron':j['id'],'job':job}))
'''
v=access.run(code)
(root/'vm-content-control.json').write_text(json.dumps(v,indent=2)+'\n')
for _ in range(30):
 time.sleep(2)
 r=access.run(access.PRE+'\nj=call("core.get_jobs",[["id","=",'+str(v['job'])+']])[0];print(json.dumps({"state":j["state"]}))')
 if r['state'] not in ['RUNNING','WAITING']:break
assert r['state']=='SUCCESS',r
r=access.run('import pathlib;print(pathlib.Path('+repr(v['stage']+'/result.json')+').read_text())')
(root/'vm-content-verification.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
access.run(access.PRE+'\nimport pathlib\ncall("cronjob.delete",'+str(v['cron'])+');p=pathlib.Path('+repr(v['stage'])+');[(p/n).unlink() for n in ["worker.py","result.json"]];p.rmdir();print("{}")')
assert r['whole_file_sha256_matches'] and r['ownership_matches'] and r['mode_matches'],'Content verification failed; no cutover'
