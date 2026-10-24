import pathlib,urllib.request,json,hashlib,zipfile,tarfile,io,subprocess,time,os
root=pathlib.Path('/opt/daemon/security-review/maintained-scanners');root.mkdir(parents=True,exist_ok=True,mode=0o700)
state={'started_at':time.time(),'state':'reviewing','engines':[]}
def save():
 p=root/'state.json';p.write_text(json.dumps(state));p.chmod(0o600)
def get(url):
 with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Project-DAEMON-security-review'}),timeout=90) as r:return r.read()
save()
try:
 for repo,name,suffix in [('projectdiscovery/nuclei','nuclei','linux_amd64.zip'),('aquasecurity/trivy','trivy','Linux-64bit.tar.gz')]:
  release=json.loads(get('https://api.github.com/repos/'+repo+'/releases/latest'));asset=next(a for a in release['assets'] if a['name'].endswith(suffix));checks=next(a for a in release['assets'] if a['name'].endswith('_checksums.txt'))
  data=get(asset['browser_download_url']);digest=hashlib.sha256(data).hexdigest();assert asset.get('digest')=='sha256:'+digest
  sums=get(checks['browser_download_url']);assert checks['digest']=='sha256:'+hashlib.sha256(sums).hexdigest();assert any(l.split()==[digest,asset['name']] for l in sums.decode().splitlines())
  (root/asset['name']).write_bytes(data)
  if suffix.endswith('.zip'):
   with zipfile.ZipFile(io.BytesIO(data)) as z:binary=z.read(name)
  else:
   with tarfile.open(fileobj=io.BytesIO(data)) as t:
    m=t.getmember(name);assert m.isfile();binary=t.extractfile(m).read()
  p=root/name;p.write_bytes(binary);p.chmod(0o600)
  scan=subprocess.run(['/usr/bin/clamscan','--no-summary',str(p)],capture_output=True,text=True,timeout=240)
  assert scan.returncode==0,'Artifact antivirus review did not pass'
  state['engines'].append({'name':name,'version':release['tag_name'],'repository':repo,'artifact_sha256':digest,'binary_sha256':hashlib.sha256(binary).hexdigest(),'publisher_digest_match':True,'checksum_match':True,'antivirus_exit':scan.returncode});save()
 state.update(state='reviewed',completed_at=time.time());save()
except Exception as e:state.update(state='failed',error=type(e).__name__);save();raise
