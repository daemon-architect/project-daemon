"""Authenticated Range exercise catalog and bounded request inbox."""
import json,pathlib,time,uuid,os,fcntl
ROOT=pathlib.Path('/var/lib/phoenix-exercises');WEB=pathlib.Path('/opt/daemon/phoenix-exercises')
ACTIONS={'start','status','request','verify','remediate','reset','stop'}
def validate(v):
 if not isinstance(v,dict) or set(v)-{'action','exercise','run','operation','payload'} or v.get('action') not in ACTIONS:raise ValueError()
 if v['action']=='start':
  if set(v)!={'action','exercise'} or v['exercise'] not in ['access','injection','logging','configuration','supply','crypto','design','authentication','integrity','exceptions']:raise ValueError()
 else:
  run=v.get('run','')
  if not isinstance(run,str) or len(run)!=32 or any(c not in '0123456789abcdef' for c in run):raise ValueError()
  if v['action']=='request':
   if set(v)!={'action','run','operation','payload'} or v['operation'] not in ['record','search','login','probe'] or not isinstance(v['payload'],dict):raise ValueError()
  elif set(v)!={'action','run'}:raise ValueError()
 return v
def read(p):
 try:return json.loads(p.read_text())
 except (OSError,ValueError):return {}
def route(h,post=False):
 path=h.path.split('?')[0]
 if path=='/range-exercises/' and not post:
  data=(WEB/'index.html').read_bytes();h.send_response(200);h.send_header('Content-Type','text/html; charset=utf-8');h.send_header('Cache-Control','no-store');h.send_header('Content-Length',str(len(data)));h.end_headers();h.wfile.write(data);return True
 if not path.startswith('/api/v1/exercises'):return False
 if post:
  if path!='/api/v1/exercises/actions':h.send_json({'error':'Unknown action'},404);return True
  try:
   size=int(h.headers.get('Content-Length','0'))
   if not 2<=size<=2048:raise ValueError()
   v=validate(json.loads(h.rfile.read(size)))
   with (ROOT/'requests/.lock').open('a') as lock:
    fcntl.flock(lock,fcntl.LOCK_EX)
    if len(list((ROOT/'requests').glob('*.json')))>=8:raise ValueError()
    ident=uuid.uuid4().hex;p=ROOT/'requests'/(ident+'.json');p.write_text(json.dumps({'id':ident,'requested_at':time.time(),'actor':'phoenix-admin','request':v}));p.chmod(0o640)
   h.security_event('range_exercise_'+v['action'],'accepted','Authorized bounded Range exercise request '+ident)
   h.send_json({'id':ident,'state':'queued'},202)
  except (ValueError,KeyError,TypeError):h.send_json({'error':'Invalid request or exercise queue full'},400)
  return True
 if path=='/api/v1/exercises':
  h.send_json({'catalog':read(WEB/'catalog.json'),'runs':[read(p) for p in sorted((ROOT/'runs').glob('*.json'),key=lambda p:p.stat().st_mtime,reverse=True)[:30]],'limits':['Administrator pilot; delegated learner accounts are not implemented.','Ten native synthetic Range teaching fixtures; Juice Shop remains unchanged.','Fixture acceptance is separate from lab Wazuh relay evidence; no native target-agent coverage is claimed.']});return True
 ident=path.removeprefix('/api/v1/exercises/results/')
 if len(ident)==32 and all(c in '0123456789abcdef' for c in ident):
  d=read(ROOT/'results'/(ident+'.json'));h.send_json(d or {'id':ident,'state':'queued'});return True
 h.send_json({'error':'Not found'},404);return True
