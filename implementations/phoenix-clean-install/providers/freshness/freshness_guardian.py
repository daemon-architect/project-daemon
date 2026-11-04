#!/usr/bin/python3
"""Verify evidence and recover fixed producers; update permits retain recovery gates."""
import datetime,fcntl,json,math,pathlib,subprocess,time
import sys
PREFIX=pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0,str(PREFIX/'usr/local/lib/daemon'))
from freshness_policy import load_profile,load_attempts,atomic_json,recovery_hold
from automation_outcomes import classify
STATE=PREFIX/'opt/daemon/state/phoenix'
PRIVATE=PREFIX/'var/lib/daemon/coverage-freshness'
OUTPUT=STATE/'coverage-freshness-current.json'
PAUSE=PREFIX/'etc/daemon/coverage-freshness.pause'
CONFIG=PREFIX/'etc/daemon/coverage-freshness.json'
from monitoring_contracts import TARGETS, SUPERVISION_NAME
def read(p):
 try:
  if p.stat().st_size>32*1024*1024:return {}
  value=json.loads(p.read_text())
  return value if isinstance(value,dict) else {}
 except (OSError,ValueError):return {}
def epoch(v):
 try:
  if isinstance(v,bool):return 0
  at=float(v) if isinstance(v,(float,int)) else datetime.datetime.fromisoformat(str(v).replace('Z','+00:00')).timestamp()
  return at if math.isfinite(at) and at>0 else 0
 except (ValueError,TypeError,OverflowError,OSError):return 0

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
 atomic_json(p,d,0o640)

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

def supervision_row(data, now):
 if not isinstance(data,dict):data={}
 issues=problems(data,180,[],now)
 if not issues and data.get('state')!='healthy':issues.append({'source':'supervisor','reason':'Guardian supervision reports an unresolved scheduling or recovery condition'})
 return {'name':SUPERVISION_NAME,'unit':'phoenix-watchdog','observed_at':epoch(data.get('observed_at')),'max_age_seconds':180,'issues':issues,'state':'healthy' if not issues else 'attention','action':'none' if not issues else 'Inspect watchdog supervision; application and baseline actions are outside its scope'}

def producer_attempts(history,targets,unit,now):
 # Several views may share one collector; all use its combined recovery budget.
 values=set()
 for name,_,producer,_,_ in targets:
  if producer!=unit:continue
  for stamp in history.get(name,[]):
   if type(stamp) in [int,float] and math.isfinite(stamp) and 0<=now-stamp<86400:values.add(stamp)
 return sorted(values)

def main():
 global STATE
 profile=load_profile(CONFIG);STATE=pathlib.Path(profile['input_state_dir'])
 PRIVATE.mkdir(parents=True,exist_ok=True,mode=0o700)
 with (PRIVATE/'lock').open('a') as lock:
  try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:return
  now=time.time();history=load_attempts(PRIVATE/'attempts.json',now);paused=PAUSE.exists();rows=[]
  for name,file,unit,ttl,nested in TARGETS:
   d=normalized_evidence(name,read(STATE/file))
   if expected_offline(name,read(STATE/'inventory-current.json'),now):
    rows.append({'name':name,'unit':unit,'observed_at':epoch(d.get('observed_at')),'max_age_seconds':ttl,'issues':[],'state':'expected_offline','action':'Range scanner is stopped; no current scan coverage claimed and no power action permitted'});continue
   issues=problems(d,ttl,nested,now)
   source_current=not issues
   outcome_attention=name in ['functional','restore_assurance'] and not issues and d.get('state') in ['attention','unavailable']
   if outcome_attention:issues.append({'source':'functional_result','reason':'Fresh application or restore acceptance requires attention; inspect the functional evidence in Jobs & recovery'})
   workflow_result=classify(d.get('hosts')) if name=='automation' else None
   workflow_attention=name=='automation' and not issues and not workflow_result['workflow_healthy']
   if workflow_attention:issues.append({'source':'workflows','reason':str(d.get('issue_count',0))+' recorded workflow or integrity findings; '+str(d.get('unavailable_hosts',0))+' hosts unavailable'})
   _,active=command(['systemctl','is-active',unit+'.timer'])
   _,enabled=command(['systemctl','is-enabled',unit+'.timer'])
   if active!='active' or enabled not in ['enabled','enabled-runtime']:issues.append({'source':'schedule','reason':'expected timer is not enabled and active'})
   _,timer_state=command(['systemctl','show',unit+'.timer','-p','SubState','--value'])
   _,service_state=command(['systemctl','is-active',unit+'.service'])
   stranded=timer_state=='elapsed' and service_state not in ['active','activating','reloading']
   if stranded:issues.append({'source':'schedule','reason':'timer elapsed without a running collector'})
   row={'name':name,'unit':unit,'observed_at':epoch(d.get('observed_at')),'max_age_seconds':ttl,'issues':issues,'state':'healthy' if not issues else 'attention','action':'none'}
   if name=='automation' and source_current:row['finding_count']=workflow_result['security_finding_count']
   if name=='automation' and not issues and workflow_result['workflow_healthy'] and workflow_result['security_finding_count']:
    row.update(state='findings',finding_count=workflow_result['security_finding_count'],action='Current schedules and service checks; '+str(workflow_result['security_finding_count'])+' security findings remain under review; baseline unchanged')
   attempts=history.get(name,[]);attempts=[t for t in attempts if 0<=now-t<86400];history[name]=attempts
   shared_attempts=producer_attempts(history,TARGETS,unit,now)
   if outcome_attention and not any(x['source']!='functional_result' for x in issues):
    row['action']='Fresh result needs review; no application restart, restore or baseline action submitted'
   elif workflow_attention and not any(x['source']!='workflows' for x in issues):
    row['action']='Fresh inspection reports findings; no service restart or baseline acceptance attempted'
   elif issues:
    hold=recovery_hold(profile['mode'],paused,active,enabled)
    if hold:row['action']=hold
    elif not permitted(shared_attempts,now):row['action']='recovery cooldown or daily limit'
    else:
     _,running=command(['systemctl','is-active',unit+'.service'])
     if running in ['active','activating','reloading']:row['action']='collector already running; no restart'
     else:
      attempts.append(now);write(PRIVATE/'attempts.json',history)
      timer_rc=0
      if stranded:timer_rc,_=command(['systemctl','restart',unit+'.timer'])
      elif active=='failed':timer_rc,_=command(['systemctl','start',unit+'.timer'])
      service_rc=timer_rc
      if timer_rc==0:service_rc,_=command(['systemctl','start','--no-block',unit+'.service'])
      row['action']='refresh queued; awaiting fresh evidence' if timer_rc==service_rc==0 else 'refresh submission failed'
   rows.append(row)
  rows.append(supervision_row(read(STATE/'watchdog-supervision-current.json'),now))
  healthy=all(x['state'] in ['healthy','expected_offline','findings'] for x in rows)
  result={'available':True,'observed_at':time.time(),'state':'healthy' if healthy else 'attention','maintenance_override':paused,'checks':rows,'policy':{'interval_seconds':60,'cooldown_seconds':900,'max_attempts_per_24h':3,'reboots_allowed':False,'agent_restarts_allowed':False,'recovery_enabled':profile['mode']=='recover','disabled_or_stopped_timers_held':True},'limit':'Checks security, media, network and storage evidence and schedules; recovery only refreshes collectors. Application faults remain visible; no host or application restarts.'}
  result['automation']=read(STATE/'automation-current.json')
  old=read(OUTPUT);write(PRIVATE/'attempts.json',history);write(OUTPUT,result)
  if old.get('state')!=result['state']:
   command(['logger','-p','daemon.info' if healthy else 'daemon.err','-t','daemon-coverage-freshness' if PREFIX==pathlib.Path('/') else 'daemon-coverage-prefix-proof','Coverage evidence '+result['state']+'; inspect Phoenix Security coverage'])
if __name__=='__main__':main()
