"""Uses Phoenix's existing authenticated GET and mutation guards."""
import json,uuid,time,fcntl,sys
from pathlib import Path
sys.path.insert(0,'/opt/daemon/phoenix-tools')
from core import ROOT,catalog,resolve,read
from evidence import exposure_changes,bundle

def valid_id(x):return len(x)==32 and all(c in '0123456789abcdef' for c in x)
def route(h,post=False):
 path=h.path.split('?')[0]
 if path=='/tools/' and not post:
  data=Path('/opt/daemon/phoenix-tools/index.html').read_bytes()
  h.send_response(200);h.send_header('Content-Type','text/html; charset=utf-8');h.send_header('Cache-Control','no-store');h.send_header('Content-Length',str(len(data)));h.end_headers();h.wfile.write(data);return True
 if not path.startswith('/api/v1/tools'):return False
 if not post:
  if path=='/api/v1/tools':
   d=catalog();jobs={p.stem:read(p,{}) for p in (ROOT/'requests').glob('*.json')};jobs.update({p.stem:read(p,{}) for p in sorted((ROOT/'results').glob('*.json'),key=lambda p:p.stat().st_mtime,reverse=True)[:200]});d['exposure_changes']=exposure_changes(list(jobs.values()));d['jobs']=sorted(jobs.values(),key=lambda j:j.get('requested_at',0),reverse=True)[:40];h.send_json(d);return True
  ident=path.removeprefix('/api/v1/tools/results/')
  if valid_id(ident):
   d=read(ROOT/'results'/(ident+'.json'),{'error':'Result not found'})
   if 'error' not in d or 'id' in d:d['evidence']=bundle(d,catalog(),[read(p,{}) for p in (ROOT/'results').glob('*.json')])
   h.send_json(d);return True
  h.send_json({'error':'Not found'},404);return True
 try:
  size=int(h.headers.get('Content-Length','0'))
  if not 2<=size<=4096:raise ValueError('Invalid request size')
  v=json.loads(h.rfile.read(size))
  if path=='/api/v1/tools/cancel':
   if not isinstance(v,dict) or set(v)!={'id'} or not isinstance(v['id'],str) or not valid_id(v['id']):raise ValueError('Invalid job')
   d=read(ROOT/'results'/(v['id']+'.json'),read(ROOT/'requests'/(v['id']+'.json'),{}))
   if d.get('state') not in ('queued','running'):raise ValueError('Job is not active')
   (ROOT/'cancel'/v['id']).touch(mode=0o640)
   h.security_event('nmap_cancel','accepted','Cancel requested for '+v['id']);h.send_json({'state':'cancel_requested'});return True
  if path!='/api/v1/tools/run':raise ValueError('Unknown action')
  current=catalog();addresses=resolve(v,current)
  with (ROOT/'requests/.lock').open('a') as lock:
   fcntl.flock(lock,fcntl.LOCK_EX)
   if len(list((ROOT/'requests').glob('*.json')))>=4:raise ValueError('Scan queue is full')
   ident=uuid.uuid4().hex
   job={'id':ident,'state':'queued','requested_at':time.time(),'actor':'phoenix-admin','request':v,'addresses':addresses}
   if v['kind']=='artifact':
    from engines import artifacts
    job['artifact']=next(a for a in artifacts() if a['id']==v['target'])
   if v['kind']=='service':job['service']=next(s for s in current.get('services',[]) if s['id']==v['target'])
   p=ROOT/'requests'/(ident+'.json');tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(job));tmp.chmod(0o640);tmp.replace(p)
  h.security_event('service_diagnostic' if v['kind']=='service' else 'nmap_run','accepted','Bounded inspection request '+ident)
  h.send_json({'id':ident,'state':'queued'},202)
 except (ValueError,TypeError,KeyError):h.send_json({'error':'Request rejected: check target availability, fresh inventory, profile and queue capacity.'},400)
 return True
