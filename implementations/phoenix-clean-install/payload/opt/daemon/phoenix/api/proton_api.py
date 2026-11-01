"""Authenticated staging and bounded activation queue; keys never enter responses."""
import pathlib,json,time,uuid,os,fcntl
from proton_profile import parse,ProfileValidationError
ROOT=pathlib.Path('/var/lib/phoenix-proton-profiles');WEB=pathlib.Path('/opt/daemon/phoenix-proton-profiles')
def route(h,post=False):
 path=h.path.split('?')[0]
 if path=='/proton-profiles/' and not post:
  raw=(WEB/'index.html').read_bytes();h.send_response(200);h.send_header('Content-Type','text/html; charset=utf-8');h.send_header('Cache-Control','no-store');h.send_header('Content-Length',str(len(raw)));h.end_headers();h.wfile.write(raw);return True
 if path=='/api/v1/proton-profiles/activate' and post:
  try:
   size=int(h.headers.get('Content-Length','0'))
   if not 1<=size<=512:raise ValueError()
   v=json.loads(h.rfile.read(size))
   if not isinstance(v,dict):raise ValueError()
   ident=v.get('profile_id')
   if set(v)!={'profile_id'} or not isinstance(ident,str) or len(ident)!=32 or any(c not in '0123456789abcdef' for c in ident):raise ValueError()
   if not (ROOT/'public/activation-ready.json').exists():raise ValueError()
   meta=json.loads((ROOT/'public'/(ident+'.json')).read_text())
   if meta.get('status')!='staged':raise ValueError()
   queue=ROOT/'activation-requests'
   with (queue/'.lock').open('a') as lock:
    fcntl.flock(lock,fcntl.LOCK_EX)
    if list(queue.glob('*.json')) or list(queue.glob('*.processing')):raise ValueError()
    p=queue/(uuid.uuid4().hex+'.json');tmp=p.with_suffix('.pending');fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'w') as f:json.dump({'profile_id':ident},f)
    tmp.replace(p)
   h.security_event('proton_profile_activation','accepted','Guarded activation queued: '+ident)
   h.send_json({'state':'queued','profile_id':ident},202)
  except (ValueError,KeyError,TypeError,OSError):h.send_json({'error':'Activation unavailable, already queued, or profile invalid.'},409)
  return True
 if path!='/api/v1/proton-profiles':return False
 if not post:
  profiles=[]
  for p in sorted((ROOT/'public').glob('*.json'),key=lambda p:p.stat().st_mtime,reverse=True)[:20]:
   try:
    if p.name in ('activation-ready.json','activation-status.json'):continue
    d=json.loads(p.read_text());profiles.append({k:d.get(k) for k in ['id','label','status','observed_at','activation_available','endpoint_validation','location','message']})
   except (OSError,ValueError):continue
  pending=[p.stem for p in (ROOT/'incoming').glob('*.json') if len(p.stem)==32 and all(c in '0123456789abcdef' for c in p.stem)]
  ready=(ROOT/'public/activation-ready.json').exists();activation={}
  try:activation=json.loads((ROOT/'public/activation-status.json').read_text())
  except (ValueError,OSError):pass
  h.send_json({'profiles':profiles,'pending':pending,'activation_available':ready,'activation':activation,'message':'Activation is explicit, holds acquisition, and changes wg4 only with rollback.'});return True
 try:
  size=int(h.headers.get('Content-Length','0'))
  if not 1<=size<=12000:raise ValueError('Upload too large.')
  v=json.loads(h.rfile.read(size))
  if not isinstance(v,dict) or set(v)!={'label','configuration'}:raise ValueError('Invalid upload.')
  parse(v['configuration'],v['label'])
  with (ROOT/'incoming/.lock').open('a') as lock:
   fcntl.flock(lock,fcntl.LOCK_EX)
   if len(list((ROOT/'incoming').glob('*.json')))+len(list((ROOT/'public').glob('*.json')))>=20:raise ValueError('Profile storage limit reached.')
   ident=uuid.uuid4().hex;p=ROOT/'incoming'/(ident+'.json');tmp=p.with_suffix('.pending');fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
   with os.fdopen(fd,'w') as f:json.dump(v,f)
   tmp.replace(p)
  h.security_event('proton_profile_upload','accepted','Profile staged for validation: '+ident)
  h.send_json({'id':ident,'state':'queued','message':'Received for protected staging. The live tunnel is unchanged.'},202)
 except ProfileValidationError as e:
  h.security_event('proton_profile_upload','rejected',str(e))
  h.send_json({'error':'Profile rejected: '+str(e)},400)
 except (ValueError,KeyError,TypeError):h.send_json({'error':'Profile rejected. Use one unmodified Proton WireGuard configuration and a plain server/location label.'},400)
 return True
