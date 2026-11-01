"""Bounded lab-only traffic status and fixed start/pause operations."""
import json,subprocess,uuid,os,fcntl,time
from pathlib import Path
ROOT=Path('/opt/daemon/state/phoenix')
def read():
 try:
  data=json.loads((ROOT/'traffic-current.json').read_text())
  if (ROOT/'traffic-requests'/'traffic-control-pending.json').exists():data['control_result']={**json.loads((ROOT/'traffic-requests'/'traffic-control-pending.json').read_text()),'status':'queued'}
  return data
 except (OSError,ValueError):return {'available':False,'vmid':642,'error':'Traffic observer has not reported yet'}
def submit(data):
 if not isinstance(data,dict) or data.get('action') not in ('start','pause','configure'):raise ValueError('Unsupported simulator action')
 action=data['action'];settings={}
 if action=='configure':
  if set(data)!={'action','profile','intensity','duration_minutes','business_hours'}:raise ValueError('Invalid profile fields')
  if data['profile'] not in ('balanced','browsing','inventory','health','mixed','files','database'):raise ValueError('Unknown activity profile')
  if data['intensity'] not in ('gentle','normal','busy'):raise ValueError('Unknown intensity')
  if type(data['duration_minutes']) is not int or data['duration_minutes'] not in (0,15,30,60,120):raise ValueError('Unsupported duration')
  if type(data['business_hours']) is not bool:raise ValueError('Invalid business-hours setting')
  settings={k:data[k] for k in ('profile','intensity','duration_minutes','business_hours')}
 elif set(data)!={'action'}:raise ValueError('Unexpected fields')
 job=uuid.uuid4().hex
 with (ROOT/'traffic-requests'/'traffic-control.lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX)
  pending=ROOT/'traffic-requests'/'traffic-control-pending.json'
  if pending.exists():raise ValueError('A traffic control is already queued')
  tmp=pending.with_suffix('.tmp');tmp.write_text(json.dumps({'id':job,'action':action,'settings':settings,'at':time.time()}));tmp.chmod(0o640);os.replace(tmp,pending)
 # The existing separate observer service processes this fixed-action request.
 # The enabled phoenix-traffic.timer consumes this queue after the current
 # observer run, normally within 20 seconds; the web API cannot control systemd.
 return {'id':job,'action':action,'status':'queued','vmid':642}
