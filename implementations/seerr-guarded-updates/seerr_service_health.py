"""Bounded local service and API readiness, including the expected installed version."""
import json,subprocess,time,urllib.request

def local_probe(timeout):
 p=subprocess.run(['systemctl','is-active','--quiet','seerr'],capture_output=True,timeout=timeout)
 if p.returncode:return None
 answers=[]
 for path in ['/api/v1/status','/api/v1/settings/public']:
  with urllib.request.urlopen('http://127.0.0.1:5055'+path,timeout=timeout) as r:
   if r.status!=200:raise RuntimeError('Local Seerr API unavailable')
   data=r.read(1024*1024+1)
   if len(data)>1024*1024:raise RuntimeError('Local API reply exceeds bound')
   answers.append(json.loads(data))
 if not all(isinstance(x,dict) for x in answers):raise RuntimeError('Invalid local API schema')
 return {'version':answers[0].get('version'),'public_settings':True}
def wait_ready(expected=None,timeout=120,probe=local_probe,clock=time.monotonic,sleep=time.sleep):
 deadline=clock()+timeout
 while clock()<deadline:
  try:
   result=probe(max(0.1,min(3,deadline-clock())))
   if result and result.get('public_settings') is True and (expected is None or str(result.get('version','')).lstrip('v')==expected.lstrip('v')):return result
  except (OSError,ValueError,RuntimeError,subprocess.SubprocessError):pass
  remaining=deadline-clock()
  if remaining>0:sleep(min(1,remaining))
 raise RuntimeError('Local Seerr service/API version readiness deadline exceeded')
