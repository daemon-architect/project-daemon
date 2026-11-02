#!/usr/bin/python3
"""Bounded, credential-free HTTPS checks for the local media navigation boundary."""
import hashlib,html.parser,http.client,json,os,pathlib,re,socket,ssl,stat,sys,tempfile,time,urllib.parse
CONFIG=pathlib.Path('/etc/daemon/media-navigation-health.json')
STATE=pathlib.Path('/var/lib/media-navigation-health/current.json')
EXPECTED_PATHS={'/sw.js','/media-recovery','/media-recovery/recover.js','/media-recovery/recover.css'}
class CheckError(ValueError):pass
class Scripts(html.parser.HTMLParser):
 def __init__(self):super().__init__();self.paths=[]
 def handle_starttag(self,tag,attrs):
  if tag!='script':return
  source=dict(attrs).get('src','');url=urllib.parse.urlsplit(source);path=url.path
  if not url.scheme and not url.netloc and path.startswith('/requests/_next/static/') and path.endswith('.js') and '..' not in urllib.parse.unquote(path).split('/') and path not in self.paths:self.paths.append(path)

def local_fetch(host,path,limit=2097152):
 for _ in range(4):
  conn=http.client.HTTPSConnection(host,443,context=ssl.create_default_context(),timeout=6)
  # SNI/hostname verification retain the configured identity; traffic stays loopback.
  conn._create_connection=lambda address,timeout,source_address=None:socket.create_connection(('127.0.0.1',443),timeout)
  try:
   conn.request('GET',path,headers={'Accept-Encoding':'identity','Cache-Control':'no-cache','User-Agent':'DAEMON-navigation-health/1'})
   response=conn.getresponse();status=response.status;headers={k.lower():v for k,v in response.getheaders()};body=response.read(limit+1)
  finally:conn.close()
  if len(body)>limit:raise CheckError('response_size_limit')
  if status in [301,302,303,307,308]:
   url=urllib.parse.urlsplit(urllib.parse.urljoin('https://'+host+path,headers.get('location','')))
   if url.scheme!='https' or url.hostname!=host or url.port not in [None,443] or url.username or url.password or url.fragment:raise CheckError('redirect_origin_changed')
   path=urllib.parse.urlunsplit(('','',url.path,url.query,''));continue
  if status!=200:raise CheckError('http_'+str(status))
  return body,headers
 raise CheckError('redirect_limit')

def assess(config,previous=None,fetch=local_fetch):
 if set(config)!={'hostname','assets'} or not re.fullmatch(r'[A-Za-z0-9.-]{1,253}',config['hostname']) or set(config['assets'])!=EXPECTED_PATHS:raise CheckError('configuration_invalid')
 if not all(re.fullmatch('[0-9a-f]{64}',s) for s in config['assets'].values()):raise CheckError('configuration_invalid')
 host=config['hostname'];checks=[]
 for path,wanted in config['assets'].items():
  body,headers=fetch(host,path)
  if hashlib.sha256(body).hexdigest()!=wanted:raise CheckError('owned_asset_mismatch')
  if 'no-store' not in headers.get('cache-control',''):raise CheckError('owned_asset_cache_policy')
  checks.append({'id':'root-retirement' if path=='/sw.js' else 'recovery-'+path.rsplit('/',1)[-1],'state':'pass'})
 body,_=fetch(host,'/requests/sw.js')
 if b"seerr-offline-requests-v6" not in body or b"'/requests/offline.html'" not in body:raise CheckError('scoped_worker_regressed')
 checks.append({'id':'scoped-seerr-worker','state':'pass'})
 body,_=fetch(host,'/requests/login');parser=Scripts();parser.feed(body.decode());paths=parser.paths
 if not 1<=len(paths)<=40:raise CheckError('registration_inventory_unknown')
 source_set=hashlib.sha256(json.dumps(paths).encode()).hexdigest();previous=previous or {};cached=previous.get('registration_asset_path');ordered=([cached] if previous.get('source_set_sha256')==source_set and cached in paths else [])+[p for p in paths if p!=cached or previous.get('source_set_sha256')!=source_set];total=0;matched=None
 for path in ordered:
  script,_=fetch(host,path);total+=len(script)
  if total>24*1024**2:raise CheckError('registration_byte_limit')
  calls=re.findall(rb'serviceWorker\.register\(\s*[\x22\x27]([^\x22\x27]+)[\x22\x27]',script)
  if not calls:continue
  if any(value!=b'/requests/sw.js' for value in calls):raise CheckError('root_registration_regressed')
  matched=path;break
 if not matched:raise CheckError('registration_not_verified')
 checks.append({'id':'client-registration-path','state':'pass'})
 return {'available':True,'observed_at':time.time(),'state':'healthy','checks':checks,'registration_asset_path':matched,'source_set_sha256':source_set,'scope':'Trusted local HTTPS delivery and registered-script scope; not a remote-device or account-login test.','credentials_used':False,'network_scope':'loopback-only'}

def main():
 started=time.monotonic()
 try:
  st=CONFIG.lstat()
  if not stat.S_ISREG(st.st_mode) or st.st_uid!=0 or st.st_mode&0o022 or st.st_size>32768:raise CheckError('configuration_ownership')
  try:previous=json.loads(STATE.read_text())
  except (OSError,ValueError):previous={}
  value=assess(json.loads(CONFIG.read_text()),previous)
 except Exception as error:value={'available':True,'observed_at':time.time(),'state':'attention','checks':[],'reason_code':str(error) if isinstance(error,CheckError) else 'guard_'+type(error).__name__,'credentials_used':False}
 value['duration_ms']=round((time.monotonic()-started)*1000);fd,name=tempfile.mkstemp(prefix='.navigation-health-',dir=STATE.parent)
 try:
  os.fchmod(fd,0o640)
  with os.fdopen(fd,'w') as f:json.dump(value,f);f.flush();os.fsync(f.fileno())
  os.replace(name,STATE)
 finally:
  if os.path.exists(name):os.unlink(name)
 print(json.dumps({'state':value['state'],'checks':len(value['checks']),'reason_code':value.get('reason_code'),'duration_ms':value['duration_ms']}));return 0 if value['state']=='healthy' else 1
if __name__=='__main__':sys.exit(main())
