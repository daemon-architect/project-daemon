import sys,json,pathlib
sys.path.insert(0,'r430-proxmox')
from integrate import node,host,ROOT
v=json.loads((ROOT/'witness-image-verification.json').read_text());assert v['checksum_verified'] and v['clamav_exit']==0
r=host('arrakis',r'''import pathlib,subprocess,json,sys,urllib.request,hashlib,os
v=json.load(sys.stdin);os.umask(0o077)
def call(method,arg):
 r=subprocess.run(['midclt','call',method,json.dumps(arg)],capture_output=True,text=True,timeout=30);assert r.returncode==0,'TrueNAS operation failed: '+method;return json.loads(r.stdout)
name='Datastore00/encrypted/quorum-witness';ds=call('pool.dataset.query',[["id","=",name]])
if not ds:call('pool.dataset.create',{'name':name,'type':'FILESYSTEM','comments':'Independent Forge quorum witness; no guest application data','refquota':17179869184,'recordsize':'64K'})
ds=call('pool.dataset.query',[["id","=",name]])[0];assert ds['encrypted'] and ds['key_loaded'] and not ds['locked']
p=pathlib.Path('/mnt')/name;f=p/'debian-base.qcow2'
if not f.exists():
 with urllib.request.urlopen(v['source'],timeout=60) as r,(p/'download.partial').open('wb') as o:
  while True:
   b=r.read(1048576)
   if not b:break
   o.write(b)
 assert hashlib.file_digest((p/'download.partial').open('rb'),'sha512').hexdigest()==v['sha512'];(p/'download.partial').replace(f)
assert hashlib.file_digest(f.open('rb'),'sha512').hexdigest()==v['sha512']
disk=p/'quorum-01.raw'
if not disk.exists():
 subprocess.run(['qemu-img','convert','-f','qcow2','-O','raw',str(f),str(disk)],check=True,capture_output=True,timeout=120)
 subprocess.run(['qemu-img','resize','-f','raw',str(disk),'8G'],check=True,capture_output=True,timeout=30)
print(json.dumps({'encrypted_dataset':True,'image_checksum_verified':True,'virtual_disk_bytes':disk.stat().st_size,'vm_created':False}))''',v,timeout=240)
(ROOT/'witness-storage-verification.json').write_text(json.dumps(r,indent=2));print(json.dumps(r))
