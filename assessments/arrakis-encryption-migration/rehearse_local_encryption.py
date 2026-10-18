"""Disposable local encryption rehearsal; production data and shares are untouched."""
import json,sys
from pathlib import Path
sys.path.insert(0,'/home/operator/daemon-ops');import tls_logging as t
code=r'''import os,pathlib,subprocess,json,time,uuid,hashlib,stat
from truenas_api_client import Client
suffix=uuid.uuid4().hex[:12];src='Datastore00/daemon-local-rehearsal-'+suffix;parent='Datastore00/daemon-encrypted-rehearsal-'+suffix;dst=parent+'/copy'
key=pathlib.Path('/run/daemon-rehearsal-'+suffix+'.key');created=[];r={'started_at':time.time(),'synthetic_only':True,'production_data_touched':False,'state':'preparing'}
def run(*a):return subprocess.check_output(a,stderr=subprocess.PIPE,text=True,timeout=40).strip()
def receive(snapshot,incremental=False):
 args=['zfs','send','-R','-c']
 if incremental:args+=['-i',src+'@baseline']
 args+=[src+'@'+snapshot]
 sender=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 receiver=subprocess.run(['zfs','receive','-u','-s','-x','encryption','-x','mountpoint','-o','readonly=on',dst],stdin=sender.stdout,capture_output=True,timeout=45)
 sender.stdout.close();_,err=sender.communicate(timeout=15)
 assert sender.returncode==0 and receiver.returncode==0,'Synthetic transfer failed'
try:
 with Client(log_py_exceptions=False) as c:
  pool=c.call('pool.query',[['name','=','Datastore00']])[0];assert pool['healthy'] and pool['status']=='ONLINE'
 assert int(run('zfs','get','-H','-p','-o','value','available','Datastore00'))>2*1024**4
 for ds in [src,parent]:assert subprocess.run(['zfs','list',ds],capture_output=True).returncode!=0
 os.umask(0o077);key.write_text(os.urandom(32).hex());key.chmod(0o600)
 run('zfs','create','-o','encryption=off','-o','quota=64M','-o','acltype=nfsv4','-o','aclinherit=passthrough','-o','recordsize=128K','-o','exec=off',src);created.append(src)
 run('zfs','create','-o','encryption=aes-256-gcm','-o','keyformat=hex','-o','keylocation=file://'+str(key),'-o','quota=64M','-o','acltype=nfsv4','-o','aclinherit=passthrough','-o','recordsize=128K','-o','exec=off',parent);created.append(parent)
 run('zfs','create','-o','recordsize=1M',src+'/child')
 f=pathlib.Path('/mnt/'+src+'/child/synthetic.bin');f.write_bytes(os.urandom(1024**2));f.chmod(0o640);os.chown(f,65534,65534);os.setxattr(f,'user.daemon-test',b'synthetic-only')
 run('zfs','snapshot','-r',src+'@baseline');receive('baseline')
 for d in [dst,dst+'/child']:run('zfs','mount',d)
 target=pathlib.Path('/mnt/'+dst+'/child/synthetic.bin')
 assert hashlib.sha256(target.read_bytes()).digest()==hashlib.sha256(f.read_bytes()).digest()
 r['initial_content_matches']=True
 f.write_bytes(os.urandom(1024**2));run('zfs','snapshot','-r',src+'@final');receive('final',True)
 assert hashlib.sha256(target.read_bytes()).digest()==hashlib.sha256(f.read_bytes()).digest()
 assert (target.stat().st_uid,target.stat().st_gid,stat.S_IMODE(target.stat().st_mode))==(65534,65534,0o640)
 assert os.getxattr(target,'user.daemon-test')==b'synthetic-only'
 assert run('zfs','get','-H','-o','value','encryption',dst+'/child')=='aes-256-gcm'
 assert run('zfs','get','-H','-o','value','encryptionroot',dst+'/child')==parent
 assert run('zfs','get','-H','-o','value','readonly',dst+'/child')=='on'
 assert run('zfs','get','-H','-p','-o','value','recordsize',dst+'/child')=='1048576'
 with Client(log_py_exceptions=False) as c:
  a=c.call('filesystem.getacl',str(f));b=c.call('filesystem.getacl',str(target))
  assert a['acltype']=='NFS4' and all(a.get(k)==b.get(k) for k in ['uid','gid','acltype','acl','aclflags'])
 r.update(state='PASS',incremental_content_matches=True,ownership_mode_xattr_matches=True,nfsv4_acl_matches=True,encrypted_with_independent_test_key=True,readonly=True,child_recordsize_preserved=True)
except Exception as e:r.update(state='FAIL',error_type=type(e).__name__)
finally:
 clean=True
 for ds in reversed(created):
  result=subprocess.run(['zfs','destroy','-r',ds],capture_output=True,timeout=40);clean=clean and result.returncode==0
 r['synthetic_datasets_removed']=clean
 # Keep a test key if cleanup failed; do not strand an encrypted leftover.
 if clean:key.unlink(missing_ok=True)
 r['temporary_key_removed']=not key.exists();r['finished_at']=time.time()
print(json.dumps(r))
'''
r=t.host('arrakis',code,timeout=150)
Path(__file__).with_name('local-encryption-rehearsal.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
if r['state']!='PASS' or not r['synthetic_datasets_removed']:raise SystemExit(1)
