"""Authenticated handlers; the HTTP process never executes SSH or capture commands."""
import json,pathlib,time,uuid,fcntl,os,mimetypes
from urllib.parse import urlparse,unquote
from argus_read import validate
ROOT=pathlib.Path('/var/lib/phoenix-soc');ASSETS=pathlib.Path('/opt/daemon/phoenix-soc');QUEUE=ROOT/'requests';RESULT=ROOT/'results'
def read(p):
 try:return json.loads(p.read_text())
 except (ValueError,OSError):return {}
def file(h,p,kind,download=False,cyber=False):
 if not p.is_file():h.send_json({'error':'File unavailable'},404);return
 encoding=None
 if cyber and p.name!='index.html':
  accepted={}
  for item in h.headers.get('Accept-Encoding','').split(','):
   parts=item.strip().split(';');q=1.0
   try:
    for part in parts[1:]:
     if part.strip().startswith('q='):q=float(part.strip()[2:])
   except ValueError:q=0
   accepted[parts[0]]=q
  for enc,suffix in [('br','.br'),('gzip','.gz')]:
   candidate=p.with_name(p.name+suffix)
   if accepted.get(enc,0)>0 and candidate.is_file():p=candidate;encoding=enc;break
 h.send_response(200)
 if encoding:h.send_header('Content-Encoding',encoding);h.send_header('Vary','Accept-Encoding')
 h.send_header('Content-Type',kind);h.send_header('Content-Length',str(p.stat().st_size));h.send_header('Cache-Control','no-store')
 if download:h.send_header('Content-Disposition','attachment; filename="'+p.name+'"')
 if cyber:h.send_header('Content-Security-Policy',"default-src 'self' blob: data:; script-src 'self' 'unsafe-eval' 'unsafe-inline' blob:; style-src 'self' 'unsafe-inline'; connect-src 'none'; worker-src 'self' blob:; form-action 'none'; object-src 'none'; frame-src 'none'; base-uri 'self'; frame-ancestors 'self'")
 h.end_headers()
 with p.open('rb') as f:
  while b:=f.read(65536):h.wfile.write(b)
def route(h,post=False):
 path=urlparse(h.path).path
 if path=='/soc' or path.startswith('/soc/'):
  if post:return False
  name=path.removeprefix('/soc/');name='index.html' if path in ['/soc','/soc/'] else name
  if name not in ['index.html','workbench.js','workbench.css']:h.send_json({'error':'Not found'},404)
  else:file(h,ASSETS/name,mimetypes.guess_type(name)[0] or 'application/octet-stream')
  return True
 if path.startswith('/cyberchef/'):
  if post:return False
  root=ASSETS/'cyberchef';p=(root/unquote(path[len('/cyberchef/'): ] or 'index.html')).resolve()
  if not p.is_relative_to(root) or p.is_symlink():h.send_json({'error':'Not found'},404)
  else:file(h,p,mimetypes.guess_type(p.name)[0] or 'application/octet-stream',cyber=True)
  return True
 if not path.startswith('/api/v1/soc/'):return False
 if post:
  if path!='/api/v1/soc/exports':h.send_json({'error':'Unknown operation'},404);return True
  try:
   size=int(h.headers.get('Content-Length','0'))
   if not 2<=size<=1024:raise ValueError('Invalid request size')
   v=json.loads(h.rfile.read(size));validate(v)
   with (QUEUE/'.lock').open('a') as lock:
    fcntl.flock(lock,fcntl.LOCK_EX)
    if len(list(QUEUE.glob('*.json')))>=3:raise ValueError('Export queue busy; wait for current jobs')
    last=QUEUE/'.last'
    if last.exists() and time.time()-last.stat().st_mtime<30:raise ValueError('Wait 30 seconds between exports')
    ident=uuid.uuid4().hex;d={'id':ident,'filter':v,'requested_at':time.time(),'state':'queued'}
    temp=QUEUE/(ident+'.tmp');temp.write_text(json.dumps(d));os.chmod(temp,0o640);temp.replace(QUEUE/(ident+'.json'));last.touch()
   h.security_event('pcap_export_requested','accepted','Scoped retained packet export '+ident);h.send_json(d,202)
  except (ValueError,TypeError,KeyError):h.send_json({'error':'Invalid filter, rate limit, or queue busy. Use two IPv4 endpoints, a five-minute window, and wait 30 seconds between requests.'},400)
  return True
 if path=='/api/v1/soc/coverage':
  d=read(ROOT/'inventory.json');d['stale']=not 0<=time.time()-d.get('observed_at',0)<300;h.send_json(d);return True
 if path=='/api/v1/soc/exports':
  rows=[read(p) for folder in [QUEUE,RESULT] for p in folder.glob('*.json') if time.time()-p.stat().st_mtime<900];rows={r.get('id'):r for r in rows if r.get('id')};h.send_json({'exports':sorted(rows.values(),key=lambda r:r.get('finished_at',r.get('requested_at',0)),reverse=True)[:20]});return True
 if path.startswith('/api/v1/soc/exports/'):
  ident=path.split('/')[-1].removesuffix('.pcap')
  if len(ident)!=32 or any(c not in '0123456789abcdef' for c in ident):h.send_json({'error':'Invalid export ID'},400);return True
  p=RESULT/(ident+'.pcap');r=read(RESULT/(ident+'.json'))
  if r.get('state')!='ready' or time.time()>r.get('expires_at',0):h.send_json({'error':'Export unavailable or expired'},410);return True
  h.security_event('pcap_download','success','Operator downloaded retained packet export '+ident);file(h,p,'application/vnd.tcpdump.pcap',True);return True
 h.send_json({'error':'Not found'},404);return True
