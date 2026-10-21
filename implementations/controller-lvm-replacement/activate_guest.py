import pathlib,subprocess,json,os,base64,sys,time,ssl,urllib.request,urllib.error,http.cookiejar,shutil
R=pathlib.Path('/var/lib/daemon/controller-replacement-staging');m=json.loads((R/'masked-units.json').read_text());mode=sys.argv[1];assert mode in ['ui','all']
selected=['phoenix-api.service','phoenix-console.service','phoenix-terminal.service'] if mode=='ui' else list(m)
for name in selected:
 p=pathlib.Path('/etc/systemd/system')/name;v=m[name]
 if p.is_symlink() and p.readlink()==pathlib.Path('/dev/null'):p.unlink()
 elif mode=='all' and name in ['phoenix-api.service','phoenix-console.service','phoenix-terminal.service']:continue
 else:raise RuntimeError('Unexpected unit state: '+name)
 if v['kind']=='file':
  p.write_bytes((R/'units'/name).read_bytes());os.chown(p,v.get('uid',0),v.get('gid',0));p.chmod(v['mode'])
  for k,x in v.get('xattrs',{}).items():os.setxattr(p,k,base64.b64decode(x))
 elif v['kind']=='symlink':p.symlink_to(v['target'])
subprocess.run(['systemctl','daemon-reload'],check=True)
if mode=='all':
 original=json.loads((R/'production-active-units.json').read_text());start=[n for n in original if n in m and not (m[n]['kind']=='symlink' and m[n]['target']=='/dev/null')]
 for i in range(0,len(start),12):subprocess.run(['systemctl','start']+start[i:i+12],check=True,timeout=180)
else:subprocess.run(['systemctl','start']+selected,check=True,timeout=45)
assert subprocess.check_output(['findmnt','-no','SOURCE','/'],text=True).strip()=='/dev/mapper/ctrlvg-root'
assert shutil.disk_usage('/').free>12*1024**3
assert all(subprocess.run(['systemctl','is-active','--quiet',n]).returncode==0 for n in ['ssh','phoenix-api','phoenix-console','phoenix-terminal'])
base='https://localhost:9400';client=urllib.request.build_opener(urllib.request.HTTPSHandler(context=ssl._create_unverified_context()),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
for _ in range(30):
 try:assert client.open(base+'/',timeout=3).status==200;break
 except (urllib.error.URLError,TimeoutError):time.sleep(1)
else:raise RuntimeError('HTTPS service unavailable')
try:client.open(base+'/api/v1/arrakis',timeout=10);raise RuntimeError('Authentication boundary missing')
except urllib.error.HTTPError as e:assert e.code==401
pw=json.loads(pathlib.Path('/opt/daemon/secrets/range/requested-credentials.json').read_text())['password'];headers={'Content-Type':'application/json','X-Phoenix-Operation':'1'}
assert client.open(urllib.request.Request(base+'/api/v1/login',data=json.dumps({'username':'admin','password':pw}).encode(),headers=headers),timeout=10).status==200
assert client.open(base+'/api/v1/arrakis',timeout=20).status==200
assert client.open(urllib.request.Request(base+'/api/v1/logout',data=b'{}',headers=headers),timeout=10).status==200
print(json.dumps({'mode':mode,'root_lvm':True,'free_bytes':shutil.disk_usage('/').free,'https_authenticated':True,'anonymous_denied':True,'hostname':subprocess.check_output(['hostname'],text=True).strip(),'restored_unit_count':len(selected)}))
