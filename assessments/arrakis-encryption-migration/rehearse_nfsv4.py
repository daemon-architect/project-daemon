import sys,json,pathlib,time,subprocess,shlex,hashlib,base64
sys.path.insert(0,'/home/operator/daemon-ops');import tls_logging as t
from remote_controller import authentication_environment
sys.path.insert(0,'/home/operator/daemon-ops/caladan-migration');import access
root=pathlib.Path(__file__).parent;stamp=str(int(time.time()));source='Datastore00/daemon-encryption-rehearsal-'+stamp;dest='caladan/enterprise/arrakis-recovery/rehearsal-'+stamp;stage='/tmp/daemon-encryption-rehearsal-'+stamp;cron=None
state={'started_at':time.time(),'source':source,'destination':dest,'synthetic_data_only':True,'state':'starting'}
def save():(root/'transfer-rehearsal.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
 v=t.host('arrakis',r'''import sys,json,subprocess,pathlib,os,hashlib,base64
v=json.load(sys.stdin);ds=v['source'];assert ds.startswith('Datastore00/daemon-encryption-rehearsal-')
def cmd(a):return subprocess.check_output(a,stderr=subprocess.PIPE)
assert subprocess.run(['zfs','list',ds],capture_output=True).returncode!=0
cmd(['zfs','create','-o','encryption=off','-o','quota=64M','-o','acltype=nfsv4','-o','aclmode=passthrough','-o','xattr=sa','-o','exec=off','-o','setuid=off','-o','devices=off',ds]);cmd(['zfs','create',ds+'/child'])
files=[]
for suffix in ['', '/child']:
 p=pathlib.Path('/mnt/'+ds+suffix+'/synthetic.bin');p.write_bytes(os.urandom(65536));p.chmod(0o640);os.chown(p,65534,65534);os.setxattr(p,'user.daemon-rehearsal',b'synthetic-validation');files.append({'relative':suffix.lstrip('/')+'/synthetic.bin' if suffix else 'synthetic.bin','sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':65536,'mode':0o640,'uid':65534,'gid':65534})
cmd(['zfs','snapshot','-r',ds+'@baseline']);stream=cmd(['zfs','send','-R','-c',ds+'@baseline'])
for item in files:
 acl=json.loads(cmd(['midclt','call','filesystem.getacl',json.dumps('/mnt/'+ds+'/'+item['relative'])]));assert acl['acltype']=='NFS4' and acl['acl'];item['acl']=acl['acl']
print(json.dumps({'stream':base64.b64encode(stream).decode(),'stream_sha256':hashlib.sha256(stream).hexdigest(),'files':files}))''',{'source':source},timeout=60)
 # Synthetic stream travels only over established pinned SSH; it contains no production files.
 remote=r'''import sys,json,pathlib,base64,hashlib
v=json.load(sys.stdin);p=pathlib.Path(v['stage']);p.mkdir(mode=0o700);b=base64.b64decode(v['stream']);assert hashlib.sha256(b).hexdigest()==v['stream_sha256'];f=p/'stream.zfs';f.write_bytes(b);f.chmod(0o600);print(json.dumps({'staged':True}))'''
 args=['ssh','-F','/dev/null','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','UserKnownHostsFile=/home/operator/daemon-ops/caladan-migration/known_hosts','-o','IdentitiesOnly=yes','-o','ConnectTimeout=8','-i','/home/operator/.ssh/daemon_ops_ed25519','-o','HostKeyAlias=192.168.80.103','truenas_admin@192.168.80.13','python3 -c '+shlex.quote(remote)]
 p=subprocess.run(args,input=json.dumps({**v,'stage':stage}),capture_output=True,text=True,timeout=30,env=authentication_environment());assert p.returncode==0 and json.loads(p.stdout)['staged']
 expected={k:v[k] for k in ['stream_sha256','files']};v.clear()
 worker=r'''import pathlib,subprocess,json,hashlib,os,time
v=CONFIG;stage=pathlib.Path(v['stage']);dest=v['dest'];state={'started_at':time.time(),'state':'running','synthetic_data_only':True}
def cmd(a):return subprocess.check_output(a,stderr=subprocess.PIPE,text=True,timeout=40).strip()
def save():p=stage/'result.json';p.write_text(json.dumps(state));p.chmod(0o644)
try:
 assert subprocess.run(['zfs','list',dest],capture_output=True).returncode!=0
 blob=(stage/'stream.zfs').read_bytes();assert hashlib.sha256(blob).hexdigest()==v['stream_sha256']
 p=subprocess.run(['zfs','receive','-u','-x','encryption','-x','mountpoint','-o','readonly=on',dest],input=blob,capture_output=True,timeout=60);assert p.returncode==0,'Receive failed'
 assert cmd(['zfs','get','-H','-o','value','readonly','caladan/enterprise/arrakis-recovery'])=='on'
 cmd(['zfs','set','readonly=off','caladan/enterprise/arrakis-recovery'])
 checks=[]
 for ds in [dest,dest+'/child']:
  assert cmd(['zfs','get','-H','-o','value','encryption',ds])=='aes-256-gcm'
  assert cmd(['zfs','get','-H','-o','value','encryptionroot',ds])=='caladan'
  assert cmd(['zfs','get','-H','-o','value','readonly',ds])=='on'
  cmd(['zfs','mount',ds]);cmd(['zfs','list','-H','-t','snapshot',ds+'@baseline'])
 for x in v['files']:
  p=pathlib.Path('/mnt/'+dest)/x['relative'];st=p.stat();assert hashlib.sha256(p.read_bytes()).hexdigest()==x['sha256'];assert st.st_uid==x['uid'] and st.st_gid==x['gid'] and st.st_mode&0o777==x['mode'];assert os.getxattr(p,'user.daemon-rehearsal')==b'synthetic-validation';acl=json.loads(cmd(['midclt','call','filesystem.getacl',json.dumps(str(p))]));assert acl['acltype']=='NFS4' and acl['acl']==x['acl'];checks.append({'relative':x['relative'],'checksum':True,'ownership_mode':True,'xattr':True,'nfsv4_acl_matches':True})
 state.update(state='verified',file_checks=checks,encrypted=True,readonly=True,recursive_snapshot_preserved=True)
except Exception as e:state.update(state='failed',reason=str(e)[:80],error_type=type(e).__name__)
finally:
 if subprocess.run(['zfs','list',dest],capture_output=True).returncode==0:
  p=subprocess.run(['zfs','destroy','-r',dest],capture_output=True,timeout=40);state['destination_removed']=p.returncode==0
 p=subprocess.run(['zfs','set','readonly=on','caladan/enterprise/arrakis-recovery'],capture_output=True);state['staging_parent_readonly_restored']=p.returncode==0
 (stage/'stream.zfs').unlink(missing_ok=True);state['finished_at']=time.time();save()
'''.replace('CONFIG',repr({**expected,'stage':stage,'dest':dest}))
 script=stage+'/worker.py'
 install=access.PRE+'worker='+repr(worker)+'\npath='+repr(script)+'''
import pathlib,hashlib,shlex
p=pathlib.Path(path);p.write_text(worker);p.chmod(0o600)
# Disabled one-shot job; no recurring scheduled execution.
command='python3 -c '+shlex.quote("import pathlib,hashlib; p=pathlib.Path("+repr(path)+"); b=p.read_bytes(); assert hashlib.sha256(b).hexdigest()=="+repr(hashlib.sha256(worker.encode()).hexdigest())+"; exec(compile(b,str(p),'exec'))")
c=call('cronjob.create',{'user':'root','command':command,'description':'Disposable Arrakis encrypted transfer rehearsal','enabled':False,'stdout':False,'stderr':False});job=call('cronjob.run',c['id']);print(json.dumps({'cron':c['id'],'job':job}))'''
 ids=access.run(install,timeout=30);cron=ids['cron']
 for _ in range(30):
  time.sleep(2)
  r=access.run('import pathlib,json;p=pathlib.Path('+repr(stage+'/result.json')+');print(p.read_text() if p.exists() else json.dumps({"state":"running"}))',timeout=15)
  if r['state']!='running':break
 state.update(result=r,state='verified' if r.get('state')=='verified' and r.get('destination_removed') else 'failed');save()
finally:
 if cron is not None:
  try:access.run(access.PRE+'call("cronjob.delete",'+str(cron)+');print(json.dumps({"removed":True}))')
  except Exception:state['temporary_job_cleanup_pending']=True
 try:
  r=t.host('arrakis',r'''import sys,json,subprocess
v=json.load(sys.stdin);ds=v['source'];assert ds.startswith('Datastore00/daemon-encryption-rehearsal-');p=subprocess.run(['zfs','destroy','-r',ds],capture_output=True,timeout=30);print(json.dumps({'source_removed':p.returncode==0}))''',{'source':source},timeout=40);state.update(r)
 except Exception:state['source_cleanup_pending']=True
 state['finished_at']=time.time();save()
print(json.dumps(state))
