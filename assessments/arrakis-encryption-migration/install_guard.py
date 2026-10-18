import sys,json,hashlib,time
from pathlib import Path
sys.path.insert(0,'/home/operator/daemon-ops/caladan-migration');import access
root=Path(__file__).parent;worker=(root/'backup_guard.py').read_text()
installer=r'''import pathlib,json,hashlib,shlex
from truenas_api_client import Client
worker=WORKER
p=pathlib.Path('/mnt/caladan/enterprise/operations/arrakis-migration/backup_guard.py');p.parent.mkdir(parents=True,exist_ok=True);p.parent.chmod(0o700)
assert not p.exists();p.write_text(worker);p.chmod(0o600)
command='python3 -c '+shlex.quote("import pathlib,hashlib; p=pathlib.Path("+repr(str(p))+"); b=p.read_bytes(); assert hashlib.sha256(b).hexdigest()=="+repr(hashlib.sha256(worker.encode()).hexdigest())+";exec(compile(b,str(p),'exec'))")
with Client(log_py_exceptions=False) as c:
 assert not c.call('cronjob.query',[['description','=','Arrakis migration destination safety guard']])
 j=c.call('cronjob.create',{'user':'root','command':command,'description':'Arrakis migration destination safety guard','schedule':{'minute':'*/10','hour':'*','dom':'*','month':'*','dow':'*'},'enabled':True,'stdout':False,'stderr':False})
 run=c.call('cronjob.run',j['id'])
 result={'cron_id':j['id'],'initial_job_id':run,'interval_minutes':10,'script_sha256':hashlib.sha256(worker.encode()).hexdigest(),'minimum_destination_free_bytes':2*1024**4,'scope':'Caladan destination only','restart_automatic':False}
 out=pathlib.Path(RESULT);out.write_text(json.dumps(result));out.chmod(0o644)
'''.replace('WORKER',repr(worker))
code=access.PRE+'\ninstaller='+repr(installer)+'\n'+r'''
import pathlib,tempfile,hashlib,shlex
stage=pathlib.Path(tempfile.mkdtemp(prefix='daemon-guard-install-'));p=stage/'install.py';installer=installer.replace('RESULT',repr(str(stage/'result.json')));p.write_text(installer);p.chmod(0o600)
command='python3 -c '+shlex.quote("import pathlib,hashlib; p=pathlib.Path("+repr(str(p))+"); b=p.read_bytes(); assert hashlib.sha256(b).hexdigest()=="+repr(hashlib.sha256(installer.encode()).hexdigest())+";exec(compile(b,str(p),'exec'))")
j=call('cronjob.create',{'user':'root','command':command,'description':'Install migration guard once','enabled':False,'stdout':False,'stderr':False});run=call('cronjob.run',j['id']);print(json.dumps({'stage':str(stage),'installer_cron':j['id'],'job':run}))
'''
s=access.run(code)
for _ in range(15):
 time.sleep(2)
 r=access.run('import pathlib,json;p=pathlib.Path('+repr(s['stage']+'/result.json')+');print(p.read_text() if p.exists() else "{}")')
 if r:break
assert r,'Installation result missing; inspect one-shot job before retry'
(root/'backup-guard-installation.json').write_text(json.dumps(r,indent=2)+'\n')
access.run(access.PRE+"\nimport shutil\ncall('cronjob.delete',"+str(s['installer_cron'])+");shutil.rmtree("+repr(s['stage'])+");print('{}')")
print(json.dumps(r))
