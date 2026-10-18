import subprocess,json,pathlib,os,time,secrets,hashlib,tempfile
os.umask(0o077);stamp=str(int(time.time()));src='Datastore00/daemon-resume-source-'+stamp;enc='Datastore00/daemon-resume-encrypted-'+stamp;dest=enc+'/received';created=[];result={'started_at':time.time(),'synthetic_data_only':True,'state':'starting'}
def run(a,**kw):return subprocess.run(a,capture_output=True,timeout=40,**kw)
def cmd(a):
 p=run(a);assert p.returncode==0,'Command failed: '+a[0]+' '+a[1];return p.stdout.decode().strip()
with tempfile.TemporaryDirectory(prefix='daemon-resume-check-',dir='/var/tmp') as tmp:
 key=pathlib.Path(tmp)/'key';key.write_bytes(secrets.token_bytes(32));key.chmod(0o600)
 try:
  assert cmd(['zpool','list','-H','-o','health','Datastore00'])=='ONLINE'
  cmd(['zfs','create','-o','quota=64M','-o','encryption=off','-o','exec=off',src]);created.append(src)
  p=pathlib.Path('/mnt/'+src+'/synthetic.bin');p.write_bytes(os.urandom(4*1024**2));p.chmod(0o600);expected=hashlib.sha256(p.read_bytes()).hexdigest();cmd(['zfs','snapshot',src+'@baseline'])
  cmd(['zfs','create','-o','quota=64M','-o','encryption=aes-256-gcm','-o','keyformat=raw','-o','keylocation=file://'+str(key),'-o','exec=off',enc]);created.append(enc)
  stream=run(['zfs','send',src+'@baseline']);assert stream.returncode==0
  partial=run(['zfs','receive','-s','-u','-x','encryption','-o','readonly=on',dest],input=stream.stdout[:len(stream.stdout)//2]);assert partial.returncode!=0,'Expected truncated stream failure'
  token=cmd(['zfs','get','-H','-o','value','receive_resume_token',dest]);assert token not in ['','-'],'Resume token missing'
  remaining=run(['zfs','send','-t',token]);assert remaining.returncode==0
  resumed=run(['zfs','receive','-s','-u',dest],input=remaining.stdout);assert resumed.returncode==0,'Resume receive failed'
  assert cmd(['zfs','get','-H','-o','value','receive_resume_token',dest])=='-'
  assert cmd(['zfs','get','-H','-o','value','encryption',dest])=='aes-256-gcm'
  assert cmd(['zfs','get','-H','-o','value','readonly',dest])=='on'
  cmd(['zfs','mount',dest]);assert hashlib.sha256(pathlib.Path('/mnt/'+dest+'/synthetic.bin').read_bytes()).hexdigest()==expected
  result.update(state='verified',truncated_stream_rejected=True,resume_token_created=True,resume_completed=True,resume_token_cleared=True,checksum_matches=True,encrypted_destination=True,readonly_destination=True,bytes=4*1024**2)
 except Exception as e:result.update(state='failed',reason=str(e)[:100],error_type=type(e).__name__)
 finally:
  result['cleanup']={}
  for ds in reversed(created):result['cleanup']['encrypted' if ds==enc else 'source']=run(['zfs','destroy','-r',ds]).returncode==0
  key.unlink(missing_ok=True);result['temporary_key_removed']=not key.exists();result['finished_at']=time.time()
print(json.dumps(result))
