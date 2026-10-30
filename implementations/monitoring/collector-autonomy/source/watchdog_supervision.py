"""Supervise the collector guardian from Phoenix's existing API watchdog.

Only the fixed guardian service/timer may be started. No application restart,
firmware, package installation, host power or integrity-baseline action exists.
"""
import fcntl,json,math,pathlib,stat,subprocess,time
RECEIPT=pathlib.Path('/opt/daemon/state/phoenix/coverage-freshness-current.json')
OUTPUT=pathlib.Path('/opt/daemon/state/phoenix/watchdog-supervision-current.json')
PRIVATE=pathlib.Path('/var/lib/daemon/watchdog-supervision')
PAUSE=pathlib.Path('/etc/daemon/coverage-freshness.pause')
UNIT='daemon-coverage-freshness'

def recent_attempts(values, now):
    out=[]
    for value in values if isinstance(values,list) else []:
        if not isinstance(value,(int,float)) or isinstance(value,bool):continue
        try:stamp=float(value)
        except (OverflowError,ValueError):continue
        if math.isfinite(stamp) and 0<=now-stamp<86400:out.append(stamp)
    return out[-32:]

def decision(data, now, paused, enabled, active, attempts, running=False):
    if not isinstance(data,dict):data={}
    try:
        stamp=float(data['observed_at'])
        fresh=data.get('available') is True and math.isfinite(stamp) and 0<=now-stamp<=180
    except (TypeError,ValueError,KeyError,OverflowError):fresh=False
    if paused:return 'maintenance','explicit_pause'
    if enabled is None or active is None:return 'attention','schedule_inspection_unavailable'
    if not enabled:return 'attention','schedule_disabled_or_masked'
    if fresh and active:return 'healthy','guardian_current'
    if running:return 'waiting','guardian_already_running'
    recent=recent_attempts(attempts,now)
    if len(recent)>=3 or (recent and now-max(recent)<900):return 'attention','recovery_budget_or_cooldown'
    return 'attention','refresh_guardian'

def command(args):
    try:p=subprocess.run(args,capture_output=True,text=True,timeout=10)
    except (OSError,subprocess.TimeoutExpired):return 124,''
    return p.returncode,p.stdout.strip()

def recover(run=command):
    timer_rc,_=run(['systemctl','start','--no-block',UNIT+'.timer'])
    service_rc,_=run(['systemctl','start','--no-block',UNIT+'.service'])
    return timer_rc==service_rc==0

def read(path, default):
    try:
        st=path.lstat()
        if not stat.S_ISREG(st.st_mode) or st.st_uid!=0 or st.st_mode&0o022 or st.st_size>131072:return default
        return json.loads(path.read_text())
    except (OSError,ValueError):return default

def write(path,value,mode):
    p=path.with_suffix('.pending');p.write_text(json.dumps(value,indent=2));p.chmod(mode);p.replace(path)

def main():
    PRIVATE.mkdir(parents=True,exist_ok=True,mode=0o700)
    with (PRIVATE/'lock').open('a') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return
        now=time.time();data=read(RECEIPT,{})
        if not isinstance(data,dict):data={}
        attempts=read(PRIVATE/'attempts.json',[])
        if not isinstance(attempts,list):attempts=[]
        attempts=recent_attempts(attempts,now)
        _,enabled=command(['systemctl','is-enabled',UNIT+'.timer'])
        _,active=command(['systemctl','is-active',UNIT+'.timer'])
        _,running=command(['systemctl','is-active',UNIT+'.service'])
        enabled_state=True if enabled=='enabled' else False if enabled in ['disabled','masked','static'] else None
        active_state=True if active=='active' else False if active in ['inactive','failed'] else None
        state,reason=decision(data,now,PAUSE.exists(),enabled_state,active_state,attempts,running in ['active','activating','reloading'])
        action='none'
        if reason=='refresh_guardian':
            attempts.append(now);write(PRIVATE/'attempts.json',attempts,0o600)
            action='refresh_queued_awaiting_receipt' if recover() else 'refresh_submission_failed'
        out={'available':True,'observed_at':now,'state':state,'reason':reason,'action':action,'supervised_unit':UNIT,'timer_enabled':enabled=='enabled','timer_active':active=='active','guardian_observed_at':data.get('observed_at'),'guardian_state':data.get('state'),'policy':{'interval_seconds':60,'evidence_deadline_seconds':180,'cooldown_seconds':900,'max_attempts_per_24h':3,'application_restarts_allowed':False,'baseline_changes_allowed':False}}
        previous=read(OUTPUT,{})
        if not isinstance(previous,dict):previous={}
        write(OUTPUT,out,0o644)
        if previous.get('state')!=state or action!='none':
            command(['logger','-p','daemon.err' if state=='attention' else 'daemon.info','-t','daemon-watchdog-supervision','Collector guardian '+state+'; '+reason+'; '+action])
if __name__=='__main__':main()
