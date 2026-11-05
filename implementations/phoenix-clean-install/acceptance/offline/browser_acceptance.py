#!/usr/bin/python3
"""Actual NIC-free Phoenix browser acceptance through a lease-bound guest-agent relay."""
import argparse,asyncio,base64,hashlib,http.server,json,os,pathlib,re,shlex,ssl,stat,subprocess,tempfile,threading,time
PAGES=['operations','command','topology','services','assets','investigations','security-coverage','records','updates','plex','operate','workqueue','livetv','availability']
class Rejected(ValueError):pass

def protected_json(path,limit=32768):
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 with os.fdopen(fd,'r') as f:
  st=os.fstat(f.fileno())
  if not stat.S_ISREG(st.st_mode) or st.st_uid not in {0,os.geteuid()} or st.st_mode&0o077 or st.st_size>limit:raise Rejected('Unsafe private input')
  text=f.read(limit+1)
 if len(text)>limit:raise Rejected('Input limit')
 return json.loads(text)

def validate_lease(lease,now):
 if set(lease)!={'run_id','vmid','git_commit','git_archive_sha256','deadline'} or lease.get('vmid')!=9911 or not re.fullmatch('[a-f0-9]{32}',str(lease.get('run_id',''))) or not re.fullmatch('[a-f0-9]{40}',str(lease.get('git_commit',''))) or not re.fullmatch('[a-f0-9]{64}',str(lease.get('git_archive_sha256',''))) or type(lease.get('deadline')) not in [int,float] or not now+120<lease['deadline']<=now+5400:raise Rejected('Invalid isolated lease')

def permitted(method,path,length):
 return type(length) is int and 0<=length<=4096 and isinstance(path,str) and path.startswith('/') and not path.startswith('//') and '\r' not in path and '\n' not in path and (method=='GET' or method=='POST' and path=='/api/v1/login')

GUEST=r'''import json,sys,base64,ssl,urllib.request,urllib.error
v=json.load(sys.stdin);headers={k:val for k,val in v['headers'].items() if k.lower() in ['cookie','content-type','x-phoenix-operation']};headers['Host']='localhost:9400'
if v['method']=='POST':headers['Origin']='https://localhost:9400'
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*args):return None
opener=urllib.request.build_opener(urllib.request.HTTPSHandler(context=ssl.create_default_context(cafile='/etc/daemon/pki/phoenix/root-ca.crt')),NoRedirect());req=urllib.request.Request('https://localhost:9400'+v['path'],data=base64.b64decode(v['body']) if v['method']=='POST' else None,headers=headers,method=v['method'])
try:
 with opener.open(req,timeout=12) as r:status=r.status;body=r.read(4*1024*1024+1);response=dict(r.headers)
except urllib.error.HTTPError as error:status=error.code;body=error.read(65536);response=dict(error.headers)
assert len(body)<=4*1024*1024
print(json.dumps({'status':status,'headers':response,'body':base64.b64encode(body).decode()}))'''
FORGE=r'''import sys,subprocess,json,pathlib,time
v=sys.stdin.read();expected=EXPECTED_LEASE;lease=json.loads(pathlib.Path('/var/lib/daemon/phoenix-clean-acceptance/lease.json').read_text());assert all(lease.get(k)==x for k,x in expected.items()) and lease['deadline']>time.time()+120
cfg=json.loads(subprocess.check_output(['pvesh','get','/nodes/forge-01/qemu/9911/config','--output-format','json'],text=True));assert cfg.get('description')=='phoenix-clean-acceptance:'+lease['run_id'] and not any(k.startswith('net') for k in cfg) and not int(cfg.get('onboot',0));assert subprocess.run(['systemctl','is-active','--quiet','daemon-phoenix-clean-guard.timer']).returncode==0
q=subprocess.run(['qm','guest','exec','9911','--timeout','25','--pass-stdin','1','--','python3','-c',GUEST_CODE],input=v,capture_output=True,text=True,timeout=30);assert q.returncode==0;result=json.loads(q.stdout);assert result.get('exitcode')==0 and not result.get('out-truncated');print(result['out-data'])'''

def relay_handler(profile,lease,evidence):
 host=profile['ssh_host']
 if not isinstance(host,str) or not re.fullmatch('[A-Za-z0-9._:-]{1,253}',host) or host.startswith('-'):raise Rejected('Invalid SSH host')
 for k in ['ssh_identity','ssh_known_hosts','browser_binary']:
  if not isinstance(profile.get(k),str) or not pathlib.Path(profile[k]).is_absolute() or not pathlib.Path(profile[k]).is_file():raise Rejected('Missing local prerequisite')
 script=FORGE.replace('EXPECTED_LEASE',repr(lease)).replace('GUEST_CODE',repr(GUEST));compile(script,'native_guest_relay','exec');ssh=['ssh','-F','/dev/null','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','IdentitiesOnly=yes','-o','ConnectTimeout=8','-o','UserKnownHostsFile='+profile['ssh_known_hosts'],'-i',profile['ssh_identity'],'root@'+host,'python3 -c '+shlex.quote(script)];limit=threading.Semaphore(6)
 class Handler(http.server.BaseHTTPRequestHandler):
  def log_message(self,*args):pass
  def do_GET(self):self.proxy()
  def do_POST(self):self.proxy()
  def proxy(self):
   native=None
   try:
    length=int(self.headers.get('Content-Length','0'))
    if not permitted(self.command,self.path,length):self.send_error(403);return
    body=self.rfile.read(length) if length else b'';payload={'method':self.command,'path':self.path,'headers':dict(self.headers),'body':base64.b64encode(body).decode()}
    with limit:q=subprocess.run(ssh,input=json.dumps(payload),capture_output=True,text=True,timeout=60)
    if q.returncode:raise Rejected('Native isolated relay failed')
    native=json.loads(q.stdout);body=base64.b64decode(native['body'],validate=True)
    if type(native.get('status')) is not int or not 100<=native['status']<=599 or len(body)>4*1024*1024:raise Rejected('Native reply bounds')
    evidence['responses'].append({'path':self.path.split('?')[0],'status':native['status']});self.send_response(native['status'])
    for k,v in native['headers'].items():
     if k.lower() not in ['connection','content-length','transfer-encoding','server','date']:self.send_header(k,v)
    self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
   except (BrokenPipeError,ConnectionResetError,ssl.SSLEOFError) as error:
    row={'path':self.path.split('?')[0],'category':type(error).__name__,'native_status':native.get('status') if isinstance(native,dict) else None}
    if isinstance(native,dict) and type(native.get('status')) is int and native['status']<500:evidence['client_cancellations'].append(row)
    else:evidence['failures'].append(row)
   except Exception as error:
    evidence['failures'].append({'path':self.path.split('?')[0],'category':type(error).__name__})
    try:self.send_error(502)
    except (OSError,ssl.SSLError):pass
 return Handler

async def run(profile,lease,credential,port):
 from playwright.async_api import async_playwright
 validate_lease(lease,time.time())
 if not isinstance(credential.get('password'),str) or not 1<=len(credential['password'])<=1024 or any(x in credential['password'] for x in ['\x00','\r','\n']):raise Rejected('Invalid protected credential')
 if type(port) is not int or not 1024<=port<=65535 or not re.fullmatch(r'R\d+\.\d+',profile.get('expected_ui_version','')):raise Rejected('Invalid browser profile')
 evidence={'responses':[],'client_cancellations':[],'failures':[]};rows=[];blocked=[];result={'source_commit':lease['git_commit'],'archive_sha256':lease['git_archive_sha256'],'expected_ui_version':profile['expected_ui_version'],'guest_network_interfaces':0,'guest_onboot':False,'views':rows,'production_operations':0,'screenshots_captured':False};failure=None
 with tempfile.TemporaryDirectory(prefix='daemon-browser-tls-') as td:
  root=pathlib.Path(td);key=root/'key.pem';cert=root/'cert.pem';q=subprocess.run(['openssl','req','-x509','-newkey','ec','-pkeyopt','ec_paramgen_curve:P-256','-nodes','-days','1','-keyout',str(key),'-out',str(cert),'-subj','/CN=localhost','-addext','subjectAltName=IP:127.0.0.1,DNS:localhost'],capture_output=True,timeout=15)
  if q.returncode:raise Rejected('Local QA TLS creation failed')
  key.chmod(0o600);server=http.server.ThreadingHTTPServer(('127.0.0.1',port),relay_handler(profile,lease,evidence));tls=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);tls.load_cert_chain(cert,key);server.socket=tls.wrap_socket(server.socket,server_side=True);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
  try:
   env=dict(os.environ)
   for k,name in [('ld_library_path','LD_LIBRARY_PATH'),('fontconfig_file','FONTCONFIG_FILE')]:
    if profile.get(k):env[name]=profile[k]
   async with async_playwright() as p:
    browser=await p.chromium.launch(executable_path=profile['browser_binary'],headless=True,env=env);result['browser_version']=browser.version
    for width in [1440,390]:
     ctx=await browser.new_context(ignore_https_errors=True,viewport={'width':width,'height':1000});page=await ctx.new_page();errors=[];page.on('pageerror',lambda error:errors.append(type(error).__name__));base='https://127.0.0.1:'+str(port)
     async def scope(route):
      if not route.request.url.startswith(base+'/'):blocked.append(True);await route.abort('blockedbyclient')
      else:await route.continue_()
     await page.route('**/*',scope);await page.goto(base+'/#operations',timeout=60000);await page.wait_for_selector('#login[open]',timeout=45000);await page.locator('#password').fill(credential['password']);await page.locator('#login-form button').click();await page.wait_for_selector('#login[open]',state='hidden',timeout=45000);await page.wait_for_selector('.read-only-notice',timeout=60000);await page.wait_for_selector('[data-functional-group]',timeout=30000)
     for name in PAGES:
      await page.evaluate('(name)=>{location.hash=name}',name);await page.wait_for_timeout(2200);await page.locator('main').first.wait_for(state='visible',timeout=20000);rows.append({'page':name,'width':width,'read_only_notice':await page.locator('.read-only-notice').is_visible(),'expected_version':profile['expected_ui_version'] in await page.locator('#release-open').inner_text(),'content_present':len((await page.locator('main').first.text_content() or '').strip())>25,'overflow':await page.evaluate('document.documentElement.scrollWidth>innerWidth+1'),'javascript_errors':list(errors)})
     await page.wait_for_timeout(1000);await ctx.close()
    await browser.close()
  except Exception as error:failure=type(error).__name__
  finally:server.shutdown();server.server_close();thread.join(timeout=5)
 result.update(observed_at=time.time(),qa_error_type=failure,relay_failures=evidence['failures'],client_cancellations=evidence['client_cancellations'],verified_native_responses=len(evidence['responses']),http_server_error_count=sum(x['status']>=500 for x in evidence['responses']),external_requests_blocked=len(blocked),native_tls_verified=bool(evidence['responses']),loopback_browser_qa_tls_only=True,raw_response_bodies_retained=False,credentials_returned=False)
 result['accepted']=failure is None and len(rows)==28 and not result['relay_failures'] and not result['http_server_error_count'] and all(r['read_only_notice'] and r['expected_version'] and r['content_present'] and not r['overflow'] and not r['javascript_errors'] for r in rows)
 return result

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--profile',required=True,type=pathlib.Path);ap.add_argument('--lease',required=True,type=pathlib.Path);ap.add_argument('--credential-file',required=True,type=pathlib.Path);ap.add_argument('--receipt',required=True,type=pathlib.Path);ap.add_argument('--port',type=int,default=9446);a=ap.parse_args()
 try:result=asyncio.run(run(protected_json(a.profile),protected_json(a.lease),protected_json(a.credential_file),a.port))
 except Exception as error:result={'observed_at':time.time(),'accepted':False,'error_type':type(error).__name__,'credentials_returned':False}
 a.receipt.write_text(json.dumps(result,indent=2)+'\n');a.receipt.chmod(0o600);print(json.dumps({'accepted':result['accepted'],'views':len(result.get('views',[])),'relay_failures':len(result.get('relay_failures',[])),'client_cancellations':len(result.get('client_cancellations',[])),'http_server_errors':result.get('http_server_error_count'),'qa_error_type':result.get('qa_error_type',result.get('error_type'))}));return 0 if result['accepted'] else 1
if __name__=='__main__':raise SystemExit(main())
