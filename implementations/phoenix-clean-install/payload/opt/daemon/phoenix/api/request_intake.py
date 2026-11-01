"""Claim bounded requests into worker-owned records; never trust result/status fields."""
import json,os,re,stat,time
from pathlib import Path
from operations import ACTIONS,MUTATIONS,GLOBAL,BULK
FIELDS={'id','action','vmid','status','created_at','authorization','expires_at','vmids','expected_names','expected_name','cores','memory','request_context'}
def validate(job,filename):
 if not isinstance(job,dict) or set(job)-FIELDS:raise ValueError('Unexpected request fields')
 if not re.fullmatch('[0-9a-f]{32}',filename.removesuffix('.json')) or job.get('id')+'.json'!=filename:raise ValueError('Invalid request identity')
 action=job.get('action')
 if not isinstance(action,str) or action not in ACTIONS or job.get('status')!='queued':raise ValueError('Invalid action or state')
 if job.get('authorization') not in {'dashboard-operator','read-only-dashboard','ssh-authenticated-loopback'}:raise ValueError('Invalid authorization')
 if action in MUTATIONS and job['authorization']=='read-only-dashboard':raise ValueError('Mutation unauthorized')
 for key in ['created_at','expires_at']:
  if type(job.get(key)) not in (int,float) or not 0<job[key]<time.time()+600:raise ValueError('Invalid request time')
 if not 0<job['expires_at']-job['created_at']<=301:raise ValueError('Invalid lifetime')
 if action not in GLOBAL and (type(job.get('vmid')) is not int or not 100<=job['vmid']<=999999):raise ValueError('Invalid target')
 if action in BULK:
  ids=job.get('vmids');names=job.get('expected_names')
  if not isinstance(ids,list) or not 1<=len(ids)<=100 or any(type(i) is not int or not 100<=i<=999999 for i in ids) or len(set(ids))!=len(ids):raise ValueError('Invalid bulk targets')
  if not isinstance(names,dict) or set(names)!={str(i) for i in ids} or any(not isinstance(n,str) or not 1<=len(n)<=128 for n in names.values()):raise ValueError('Invalid target names')
 if 'expected_name' in job and (not isinstance(job['expected_name'],str) or not 1<=len(job['expected_name'])<=128):raise ValueError('Invalid target name')
 ctx=job.get('request_context')
 if ctx is not None:
  import ipaddress
  if not isinstance(ctx,dict) or set(ctx)!={'source_ip','actor','request_id'} or ctx['actor']!='shared-dashboard-admin' or not re.fullmatch('[a-f0-9]{32}',ctx.get('request_id','')):raise ValueError('Invalid attribution')
  ipaddress.ip_address(ctx['source_ip'])
 return job

def claim(root):
 inbox=root/'requests';results=root/'jobs';results.mkdir(exist_ok=True)
 for path in sorted(inbox.glob('*.json'))[:100]:
  try:
   fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
   with os.fdopen(fd) as f:
    info=os.fstat(f.fileno())
    if not stat.S_ISREG(info.st_mode) or info.st_size>16384 or info.st_nlink!=1:raise ValueError('Invalid request file')
    job=validate(json.load(f),path.name)
   destination=results/path.name
   if destination.exists():path.unlink();continue
   temporary=results/('.'+job['id']+'.claim')
   fd=os.open(temporary,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o640)
   with os.fdopen(fd,'w') as f:json.dump(job,f);f.flush();os.fsync(f.fileno())
   os.replace(temporary,destination);path.unlink()
  except (OSError,ValueError,TypeError,KeyError):
   # Reject without executing or displaying untrusted payload content.
   print(json.dumps({'service':'Phoenix','event_action':'operation_request_rejected','event_outcome':'invalid-inbox-record'}),flush=True)
   try:path.unlink()
   except OSError:pass
