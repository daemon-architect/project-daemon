"""Align staging-parent defaults; do not rewrite file ACLs or change production shares."""
import sys,json,time
from pathlib import Path
sys.path.insert(0,'/home/operator/daemon-ops/caladan-migration');import access
worker='import pathlib,json,shlex,hashlib,time\nfrom truenas_api_client import Client\nbase=pathlib.Path(\'/mnt/caladan/enterprise/operations/arrakis-migration\')\np=base/\'completion_verifier.py\';s=SCRIPT;compile(s,str(p),\'exec\');p.write_text(s);p.chmod(0o600)\nm=base/\'source-verification-manifest.json\';m.write_text(MANIFEST);m.chmod(0o600)\ncommand=\'python3 -c \'+shlex.quote("import pathlib,hashlib; p=pathlib.Path("+repr(str(p))+"); b=p.read_bytes(); assert hashlib.sha256(b).hexdigest()=="+repr(hashlib.sha256(s.encode()).hexdigest())+";exec(compile(b,str(p),\'exec\'))")\nwith Client(log_py_exceptions=False) as c:\n assert not c.call(\'cronjob.query\',[[\'description\',\'=\',\'Arrakis migration metadata acceptance check\']])\n j=c.call(\'cronjob.create\',{\'user\':\'root\',\'command\':command,\'description\':\'Arrakis migration metadata acceptance check\',\'enabled\':True,\'schedule\':{\'minute\':\'*/5\',\'hour\':\'*\',\'dom\':\'*\',\'month\':\'*\',\'dow\':\'*\'},\'stdout\':False,\'stderr\':False})\n job=c.call(\'cronjob.run\',j[\'id\'])\n result={\'cron_id\':j[\'id\'],\'initial_job_id\':job,\'every_minutes\':5,\'read_only\':True,\'automatic_cutover\':False,\'script_sha256\':hashlib.sha256(s.encode()).hexdigest(),\'manifest_sha256\':hashlib.sha256(MANIFEST.encode()).hexdigest(),\'installed_at\':time.time()}\n r=pathlib.Path(RESULT);r.write_text(json.dumps(result));r.chmod(0o644)\n'
worker=worker.replace('SCRIPT',repr(Path(__file__).with_name('completion_verifier.py').read_text())).replace('MANIFEST',repr(Path(__file__).with_name('source-verification-manifest.json').read_text()))
code=access.PRE+'\nworker='+repr(worker)+'\n'+r'''
import pathlib,tempfile,hashlib,shlex
stage=pathlib.Path(tempfile.mkdtemp(prefix='migration-completion-verifier-'));p=stage/'worker.py';s=worker.replace('RESULT',repr(str(stage/'result.json')));p.write_text(s)
command='python3 -c '+shlex.quote("import pathlib,hashlib; p=pathlib.Path("+repr(str(p))+"); b=p.read_bytes(); assert hashlib.sha256(b).hexdigest()=="+repr(hashlib.sha256(s.encode()).hexdigest())+";exec(compile(b,str(p),'exec'))")
j=call('cronjob.create',{'user':'root','command':command,'description':'Install read-only migration completion verifier','enabled':False,'stdout':False,'stderr':False});job=call('cronjob.run',j['id']);print(json.dumps({'stage':str(stage),'cron':j['id'],'job':job}))
'''
v=access.run(code)
for _ in range(20):
 time.sleep(2)
 r=access.run(access.PRE+'\nj=call("core.get_jobs",[["id","=",'+str(v['job'])+']])[0];print(json.dumps({"state":j["state"]}))')
 if r['state'] not in ['RUNNING','WAITING']:break
assert r['state']=='SUCCESS',r
r=access.run('import pathlib;print(pathlib.Path('+repr(v['stage']+'/result.json')+').read_text())')
Path(__file__).with_name('completion-verifier-installation.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
access.run(access.PRE+'\nimport pathlib\ncall("cronjob.delete",'+str(v['cron'])+');p=pathlib.Path('+repr(v['stage'])+');[(p/n).unlink() for n in ["worker.py","result.json"]];p.rmdir();print("{}")')
