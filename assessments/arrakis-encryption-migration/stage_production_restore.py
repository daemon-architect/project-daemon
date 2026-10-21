import sys,json,hashlib,shlex,time,uuid
from pathlib import Path
sys.path.insert(0,'/home/operator/daemon-ops/caladan-migration');import access
root=Path(__file__).parent
stage=access.run("import tempfile,pathlib,json;p=pathlib.Path(tempfile.mkdtemp(prefix='daemon-restore-stage-'));p.chmod(0o700);print(json.dumps({'path':str(p)}))")['path']
folder='daemon-migration-restore-'+uuid.uuid4().hex[:12]
worker=r"""import pathlib,json,time,os,hashlib,shutil
from truenas_api_client import Client
os.nice(15)
state={'started_at':time.time(),'state':'preparing','source_vmid':523,'source':'encrypted Caladan recovery snapshot'}
receipt=pathlib.Path(STAGE)/'result.json'
def save():receipt.write_text(json.dumps(state));receipt.chmod(0o644)
save()
try:
 base=pathlib.Path('/mnt/caladan/enterprise/arrakis-recovery/production/BACKUP/.zfs/snapshot/production-recovery-20261020T232056Z')
 with Client(log_py_exceptions=False) as c:c.call('filesystem.listdir',str(base))
 candidates=[]
 for parent,dirs,files in os.walk(base,followlinks=False):
  dirs[:]=[x for x in dirs if x!='.zfs' and not (pathlib.Path(parent)/x).is_symlink()]
  for name in files:
   p=pathlib.Path(parent)/name
   if name.startswith('vzdump-qemu-523-') and name.endswith('.vma.zst') and not p.is_symlink():candidates.append(p)
 assert candidates,'No controller archive in recovery snapshot'
 source=max(candidates,key=lambda p:p.name)
 target=pathlib.Path('/mnt/caladan/enterprise/backups/forge')/FOLDER
 assert not target.exists(),'Staging name collision'
 assert shutil.disk_usage(target.parent).free>source.stat().st_size+2*1024**4
 target.mkdir(mode=0o770)
 destination=target/source.name
 state.update(state='copying',archive_bytes=source.stat().st_size);save()
 digest=hashlib.sha256()
 with source.open('rb') as a,destination.open('xb') as b:
  while True:
   chunk=a.read(8*1024**2)
   if not chunk:break
   b.write(chunk);digest.update(chunk)
  b.flush();os.fsync(b.fileno())
 assert destination.stat().st_size==source.stat().st_size
 owner=target.parent.stat();os.chown(target,owner.st_uid,owner.st_gid);os.chown(destination,owner.st_uid,owner.st_gid);target.chmod(0o700);destination.chmod(0o600)
 state.update(state='STAGED',sha256=digest.hexdigest(),archive_name=source.name,finished_at=time.time());save()
except Exception as e:state.update(state='FAILED',error_type=type(e).__name__,finished_at=time.time());save()
""".replace('pathlib.Path(STAGE)', 'pathlib.Path('+repr(stage)+')').replace('FOLDER',repr(folder))
compile(worker,'restore-stage-worker','exec')
setup=access.PRE+'\nworker='+repr(worker)+'\nstage='+repr(stage)+'\n'+r"""
import pathlib,hashlib,shlex
p=pathlib.Path(stage)/'worker.py';p.write_text(worker);p.chmod(0o600)
command='python3 -c '+shlex.quote("import pathlib,hashlib;p=pathlib.Path("+repr(str(p))+");b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=="+repr(hashlib.sha256(worker.encode()).hexdigest())+";exec(compile(b,str(p),'exec'))")
j=call('cronjob.create',{'user':'root','command':command,'description':'Stage immutable encrypted controller backup for isolated restore','enabled':False,'stdout':False,'stderr':False})
job=call('cronjob.run',j['id']);print(json.dumps({'cron':j['id'],'job':job}))
"""
job=access.run(setup)
(root/'production-restore-control.json').write_text(json.dumps({'stage':stage,'folder':folder,**job},indent=2))
print(json.dumps({'state':'STARTED','purpose':'Isolated restore from encrypted recovery copy','production_guests_modified':False}))
