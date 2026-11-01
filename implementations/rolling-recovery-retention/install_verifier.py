"""Root-only, checkpointed deployment of the recovery metadata checker and cron pin."""
import argparse,hashlib,json,os,pathlib,shlex,tempfile,time
BASE=pathlib.Path('/mnt/caladan/enterprise/operations/arrakis-migration')
DESCRIPTION='Arrakis migration metadata acceptance check'
def atomic(path,data):
 fd,name=tempfile.mkstemp(prefix='.verifier-',dir=path.parent)
 try:
  os.fchmod(fd,0o600)
  with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
  os.replace(name,path)
 finally:
  if os.path.exists(name):os.unlink(name)
def install(client,source,expected_current,base=BASE,check_only=False):
 p=base/'completion_verifier.py';old=p.read_bytes();before=hashlib.sha256(old).hexdigest()
 if before!=expected_current:raise ValueError('Installed source changed; stop and reconcile')
 compile(source,str(p),'exec');digest=hashlib.sha256(source).hexdigest()
 jobs=client.call('cronjob.query',[['description','=',DESCRIPTION]])
 if len(jobs)!=1:raise ValueError('Expected one existing metadata cron')
 j=jobs[0]
 if not j['enabled'] or j['schedule']['minute']!='*/5' or before not in j['command']:raise ValueError('Native schedule or integrity pin differs')
 if check_only:
  if digest!=before:raise ValueError('Requested source is not deployed')
  return {'state':'CHECKED','sha256':digest,'enabled':True,'schedule':j['schedule']}
 cp=base/('verifier-before-scheduled-overlap-'+str(time.time_ns()));cp.mkdir(mode=0o700);atomic(cp/p.name,old);atomic(cp/'cron-command.json',json.dumps({'id':j['id'],'command':j['command']}).encode())
 command='python3 -c '+shlex.quote("import pathlib,hashlib;p=pathlib.Path("+repr(str(p))+");b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=="+repr(digest)+";exec(compile(b,str(p),'exec'))")
 try:
  atomic(p,source);client.call('cronjob.update',j['id'],{'command':command})
  actual=client.call('cronjob.query',[['id','=',j['id']]])[0]
  if actual['schedule']!=j['schedule'] or not actual['enabled'] or digest not in actual['command']:raise ValueError('Native pin acceptance failed')
 except Exception:
  atomic(p,old);client.call('cronjob.update',j['id'],{'command':j['command']});raise
 return {'state':'DEPLOYED','before_sha256':before,'sha256':digest,'rollback_checkpoint':cp.name,'schedule':j['schedule'],'run_required':True}
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--source',type=pathlib.Path,required=True);parser.add_argument('--expected-current-sha256',required=True);parser.add_argument('--check',action='store_true');args=parser.parse_args()
 if os.geteuid()!=0:raise PermissionError('Requires local root on the destination NAS')
 from truenas_api_client import Client
 with Client(log_py_exceptions=False) as c:r=install(c,args.source.read_bytes(),args.expected_current_sha256,check_only=args.check)
 print(json.dumps(r))
if __name__=='__main__':
 try:main()
 except Exception as e:print(json.dumps({'state':'STOP','error_type':type(e).__name__}));raise SystemExit(1)
