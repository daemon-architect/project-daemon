#!/usr/bin/python3
"""Verify coverage evidence and recover only allowlisted read-only collectors."""
import datetime,fcntl,json,pathlib,subprocess,time
STATE=pathlib.Path('/opt/daemon/state/phoenix')
PRIVATE=pathlib.Path('/var/lib/daemon/coverage-freshness')
OUTPUT=STATE/'coverage-freshness-current.json'
PAUSE=pathlib.Path('/etc/daemon/coverage-freshness.pause')
TARGETS=[
 ('wazuh','infrastructure-security-current.json','phoenix-cerberus-observer',180,[('endpoint_coverage',180),('coverage_health',180),('index_coverage',600)]),
 ('delivery','coverage-remediation-current.json','daemon-coverage-receipts',1200,[]),
 ('network','feed-coverage-current.json','phoenix-feed-coverage',720,[]),
 ('deep','argus-deep-current.json','phoenix-argus-deep',180,[]),
]
def read(p):
 try:return json.loads(p.read_text())
 except (OSError,ValueError):return {}
def epoch(v):
 try:
  if isinstance(v,(float,int)):return float(v)
  return datetime.datetime.fromisoformat(str(v).replace('Z','+00:00')).timestamp()
 except (ValueError,TypeError,OverflowError):return 0

def check(data,ttl,now):
 if not isinstance(data,dict) or not data:return 'missing evidence'
 at=epoch(data.get('observed_at'));age=now-at
 if not at:return 'missing observation timestamp'
 if age < -5:return 'observation timestamp is in the future'
 if age>ttl:return 'observation expired'
 if data.get('available') is False or data.get('stale') or data.get('error') or data.get('errors'):return 'producer reports unavailable evidence'
 return None

def problems(data,ttl,nested,now):
 out=[];reason=check(data,ttl,now)
 if reason:out.append({'source':'snapshot','reason':reason})
 for key,limit in nested:
  reason=check(data.get(key),limit,now)
  if reason:out.append({'source':key,'reason':reason})
 return out

def permitted(history,now):
 recent=[x for x in history if 0<=now-x<86400]
 return len(recent)<3 and (not history or now-max(history)>=900)

def write(p,d):
 tmp=p.with_suffix('.new');tmp.write_text(json.dumps(d,indent=2));tmp.chmod(0o640);tmp.replace(p)

def command(args):
 p=subprocess.run(args,capture_output=True,text=True,timeout=12)
 return p.returncode,p.stdout.strip()

def main():
 PRIVATE.mkdir(parents=True,exist_ok=True,mode=0o700)
 with (PRIVATE/'lock').open('a') as lock:
  try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:return
  now=time.time();history=read(PRIVATE/'attempts.json');paused=PAUSE.exists();rows=[]
  for name,file,unit,ttl,nested in TARGETS:
   d=read(STATE/file);issues=problems(d,ttl,nested,now)
   _,active=command(['systemctl','is-active',unit+'.timer'])
   _,enabled=command(['systemctl','is-enabled',unit+'.timer'])
   if active!='active' or enabled!='enabled':issues.append({'source':'schedule','reason':'expected timer is not enabled and active'})
   row={'name':name,'unit':unit,'observed_at':epoch(d.get('observed_at')),'max_age_seconds':ttl,'issues':issues,'state':'healthy' if not issues else 'attention','action':'none'}
   attempts=history.get(name,[]);attempts=[t for t in attempts if 0<=now-t<86400];history[name]=attempts
   if issues and not paused and permitted(attempts,now):
    _,running=command(['systemctl','is-active',unit+'.service'])
    if running in ['active','activating','reloading']:row['action']='collector already running; no restart'
    else:
     attempts.append(now);write(PRIVATE/'attempts.json',history)
     timer_rc,_=command(['systemctl','enable','--now',unit+'.timer'])
     service_rc,_=command(['systemctl','start','--no-block',unit+'.service'])
     row['action']='refresh queued; awaiting fresh evidence' if timer_rc==service_rc==0 else 'refresh submission failed'
   elif issues:row['action']='maintenance override' if paused else 'recovery cooldown or daily limit'
   rows.append(row)
  healthy=all(x['state']=='healthy' for x in rows)
  result={'available':True,'observed_at':time.time(),'state':'healthy' if healthy else 'attention','maintenance_override':paused,'checks':rows,'policy':{'interval_seconds':60,'cooldown_seconds':900,'max_attempts_per_24h':3,'reboots_allowed':False,'agent_restarts_allowed':False},'limit':'Checks collector output and nested timestamps, not every browser session or full security compliance.'}
  old=read(OUTPUT);write(PRIVATE/'attempts.json',history);write(OUTPUT,result)
  if old.get('state')!=result['state']:
   command(['logger','-p','daemon.info' if healthy else 'daemon.err','-t','daemon-coverage-freshness','Coverage evidence '+result['state']+'; inspect Phoenix Security coverage'])
if __name__=='__main__':main()
