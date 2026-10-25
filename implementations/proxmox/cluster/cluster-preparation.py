import sys,json
sys.path.insert(0,'r430-proxmox');from integrate import node,host,ROOT
cert=node("import pathlib,json;print(json.dumps({'certificate':pathlib.Path('/etc/daemon/config-backup/recipient.crt').read_text()}))")
for label,fn in [('forge01',lambda c,d,timeout:host('forge',c,d,timeout=timeout)),('forge02',node)]:
 r=fn(r'''import pathlib,subprocess,json,sys,time,tempfile,shutil,sqlite3,base64,os
v=json.load(sys.stdin);os.umask(0o077);p=pathlib.Path('/root/daemon-cluster-checkpoint');p.mkdir(mode=0o700,exist_ok=True)
assert not pathlib.Path('/etc/pve/corosync.conf').exists(),'Already clustered; inspect first'
if not (p/'etc-pve').exists():
 shutil.copytree('/etc/pve',p/'etc-pve',symlinks=True)
 shutil.copytree('/root/.ssh',p/'root-ssh',symlinks=True)
 with sqlite3.connect('file:/var/lib/pve-cluster/config.db?mode=ro',uri=True) as src,sqlite3.connect(p/'config.db') as dest:src.backup(dest)
 for f in ['storage.cfg','user.cfg']:
  if pathlib.Path('/etc/pve',f).exists():shutil.copy2(pathlib.Path('/etc/pve',f),p/f)
 (p/'authorized_keys').write_text(pathlib.Path('/root/.ssh/authorized_keys').read_text())
 for f in ['pveproxy-ssl.pem','pveproxy-ssl.key']:
  q=pathlib.Path('/etc/pve/local')/f
  if q.exists():shutil.copy2(q,p/f)
(p/'recipient.crt').write_text(v['certificate'])
with tempfile.TemporaryDirectory(dir='/run',prefix='cluster-checkpoint-') as d:
 tar=pathlib.Path(d)/'checkpoint.tar.gz';subprocess.run(['tar','-czf',str(tar),'-C',str(p),'etc-pve','root-ssh','config.db','storage.cfg','authorized_keys'],check=True,capture_output=True,timeout=30)
 encrypted=p/'pre-cluster.cms';subprocess.run(['openssl','cms','-encrypt','-binary','-aes-256-cbc','-outform','DER','-in',str(tar),'-out',str(encrypted),str(p/'recipient.crt')],check=True,capture_output=True,timeout=30)
print(json.dumps({'encrypted_backup':base64.b64encode(encrypted.read_bytes()).decode()}))''',cert,timeout=100)
 receipt=host('ctrl',r'''import pathlib,json,sys,base64,subprocess,tempfile,tarfile,hashlib,os
v=json.load(sys.stdin);os.umask(0o077);p=pathlib.Path('/opt/daemon/state/host-config-backups/cluster-preflight');p.mkdir(parents=True,mode=0o700,exist_ok=True);f=p/(v['label']+'.cms');f.write_bytes(base64.b64decode(v['encrypted_backup']))
with tempfile.TemporaryDirectory(dir='/run',prefix='cluster-verify-') as d:
 out=pathlib.Path(d)/'config.tar.gz';r=subprocess.run(['openssl','cms','-decrypt','-binary','-inform','DER','-in',str(f),'-inkey','/opt/daemon/secrets/forge02-backup/recipient.key','-out',str(out)],capture_output=True,timeout=30);assert r.returncode==0
 with tarfile.open(out) as t:
  names=t.getnames();assert 'config.db' in names and 'authorized_keys' in names and 'storage.cfg' in names
print(json.dumps({'host':v['label'],'off_host_encrypted_copy':True,'decryption_and_membership_verified':True,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()}))''',dict(r,label=label),timeout=50)
 (ROOT/(label+'-cluster-backup.json')).write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt))
