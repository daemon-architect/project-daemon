#!/usr/bin/python3
"""Verify coverage evidence and recover only allowlisted read-only collectors."""
import datetime,fcntl,json,pathlib,subprocess,time
STATE=pathlib.Path('/opt/daemon/state/phoenix')
PRIVATE=pathlib.Path('/var/lib/daemon/coverage-freshness')
OUTPUT=STATE/'coverage-freshness-current.json'
PAUSE=pathlib.Path('/etc/daemon/coverage-freshness.pause')
TARGETS=[('hypervisor_updates', 'hypervisor-updates-current.json', 'daemon-hypervisor-update-observer', 900, []), ('witness', 'quorum01-current.json', 'daemon-quorum01-observer', 180, [('coverage_guard', 720)]), ('wazuh', 'infrastructure-security-current.json', 'phoenix-cerberus-observer', 180, [('endpoint_coverage', 180), ('coverage_health', 180), ('index_coverage', 600)]), ('delivery', 'coverage-remediation-current.json', 'daemon-coverage-receipts', 1200, []), ('network', 'feed-coverage-current.json', 'phoenix-feed-coverage', 720, []), ('deep', 'argus-deep-current.json', 'phoenix-argus-deep', 180, []), ('plex_usage', 'plex-usage-current.json', 'daemon-plex-usage', 180, []), ('plex_health', 'plex-current.json', 'daemon-plex-health', 420, []), ('media_health', 'media-automation-current.json', 'daemon-media-health', 420, []), ('media_pipeline', 'media-pipeline-current.json', 'daemon-media-pipeline-health', 420, []), ('inventory', 'inventory-current.json', 'phoenix-inventory', 240, []), ('network_paths', 'cerberus-current.json', 'phoenix-cerberus-observer', 180, []), ('storage', 'arrakis-current.json', 'phoenix-arrakis', 300, []), ('scanner', 'scanner-current.json', 'phoenix-scanner', 300, []), ('defense_checks', 'defense-health-current.json', 'daemon-defense-health', 900, [])]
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

def normalized_evidence(name, data):
 if name == 'storage' and isinstance(data.get('errors'), list):
  data=dict(data);data['errors']=[e for e in data['errors'] if e != 'No known data errors']
 return data

def expected_offline(name, inventory, now):
 if name != 'scanner' or check(inventory,240,now):return False
 return any(g.get('vmid')==680 and g.get('name')=='RANGE-SRV-SCAN01' and g.get('status')=='stopped' for g in inventory.get('guests',[]))

def main():
 PRIVATE.mkdir(parents=True,exist_ok=True,mode=0o700)
 with (PRIVATE/'lock').open('a') as lock:
  try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:return
  now=time.time();history=read(PRIVATE/'attempts.json');paused=PAUSE.exists();rows=[]
  for name,file,unit,ttl,nested in TARGETS:
   d=normalized_evidence(name,read(STATE/file))
   if expected_offline(name,read(STATE/'inventory-current.json'),now):
    rows.append({'name':name,'unit':unit,'observed_at':epoch(d.get('observed_at')),'max_age_seconds':ttl,'issues':[],'state':'expected_offline','action':'Range scanner is stopped; no current scan coverage claimed and no power action permitted'});continue
   issues=problems(d,ttl,nested,now)
   _,active=command(['systemctl','is-active',unit+'.timer'])
   _,enabled=command(['systemctl','is-enabled',unit+'.timer'])
   if active!='active' or enabled!='enabled':issues.append({'source':'schedule','reason':'expected timer is not enabled and active'})
   _,timer_state=command(['systemctl','show',unit+'.timer','-p','SubState','--value'])
   _,service_state=command(['systemctl','is-active',unit+'.service'])
   stranded=timer_state=='elapsed' and service_state not in ['active','activating','reloading']
   if stranded:issues.append({'source':'schedule','reason':'timer elapsed without a running collector'})
   row={'name':name,'unit':unit,'observed_at':epoch(d.get('observed_at')),'max_age_seconds':ttl,'issues':issues,'state':'healthy' if not issues else 'attention','action':'none'}
   attempts=history.get(name,[]);attempts=[t for t in attempts if 0<=now-t<86400];history[name]=attempts
   if issues and not paused and permitted(attempts,now):
    _,running=command(['systemctl','is-active',unit+'.service'])
    if running in ['active','activating','reloading']:row['action']='collector already running; no restart'
    else:
     attempts.append(now);write(PRIVATE/'attempts.json',history)
     timer_rc,_=command(['systemctl','enable','--now',unit+'.timer'])
     if stranded and timer_rc==0:timer_rc,_=command(['systemctl','restart',unit+'.timer'])
     service_rc,_=command(['systemctl','start','--no-block',unit+'.service'])
     row['action']='refresh queued; awaiting fresh evidence' if timer_rc==service_rc==0 else 'refresh submission failed'
   elif issues:row['action']='maintenance override' if paused else 'recovery cooldown or daily limit'
   rows.append(row)
  healthy=all(x['state'] in ['healthy','expected_offline'] for x in rows)
  result={'available':True,'observed_at':time.time(),'state':'healthy' if healthy else 'attention','maintenance_override':paused,'checks':rows,'policy':{'interval_seconds':60,'cooldown_seconds':900,'max_attempts_per_24h':3,'reboots_allowed':False,'agent_restarts_allowed':False},'limit':'Checks security, media, network and storage evidence and schedules; recovery only refreshes collectors. Application faults remain visible; no host or application restarts.'}
  old=read(OUTPUT);write(PRIVATE/'attempts.json',history);write(OUTPUT,result)
  if old.get('state')!=result['state']:
   command(['logger','-p','daemon.info' if healthy else 'daemon.err','-t','daemon-coverage-freshness','Coverage evidence '+result['state']+'; inspect Phoenix Security coverage'])
if __name__=='__main__':main()
