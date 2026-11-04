"""Independently supervise the fixed freshness guardian; never enable a schedule."""
import fcntl
import json
import math
import os
from pathlib import Path
import stat
import subprocess
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
from freshness_policy import atomic_json

ROOT=Path(__file__).resolve().parents[4]
PROFILE=ROOT/'etc/daemon/watchdog-supervision.json'
OUTPUT=ROOT/'opt/daemon/state/phoenix/watchdog-supervision-current.json'
PRIVATE=ROOT/'var/lib/daemon/watchdog-supervision'
PAUSE=ROOT/'etc/daemon/coverage-freshness.pause'
UNIT='daemon-coverage-freshness'
SCHEMA='daemon.watchdog-supervision.v1'

def protected_json(path,limit=131072,private=False):
    meta=path.lstat()
    if not stat.S_ISREG(meta.st_mode) or meta.st_uid!=0 or meta.st_mode & (0o077 if private else 0o022) or meta.st_size>limit:
        raise ValueError('Unsafe watchdog input metadata')
    return json.loads(path.read_text())

def profile(path):
    value=protected_json(path,16384,True)
    if not isinstance(value,dict) or set(value)!={'schema','mode','input_state_dir'} or value['schema']!=SCHEMA or value['mode'] not in ['observe','recover']:
        raise ValueError('Invalid watchdog policy')
    p=value['input_state_dir']
    if not isinstance(p,str) or not p.startswith('/') or '..' in Path(p).parts or any(x in p for x in ['\n','\r','\x00','<','>']):
        raise ValueError('Invalid watchdog input directory')
    return value

def recent_attempts(values,now):
    if not isinstance(values,list) or len(values)>2048:
        raise ValueError('Invalid watchdog recovery history')
    try:valid=all(type(x) in [int,float] and math.isfinite(x) and 0<x<=now for x in values)
    except (ValueError,OverflowError):valid=False
    if not valid:raise ValueError('Invalid watchdog recovery history')
    return [float(x) for x in values if now-x<86400]

def load_attempts(path,now):
    try:value=protected_json(path,131072,True)
    except FileNotFoundError:return []
    return recent_attempts(value,now)

def decision(data,now,paused,enabled,active,attempts,running=False,mode='recover'):
    if not isinstance(data,dict):data={}
    stamp=data.get('observed_at')
    try:fresh=type(stamp) in [int,float] and math.isfinite(stamp) and data.get('available') is True and 0<=now-stamp<=180
    except (ValueError,OverflowError):fresh=False
    if paused:return 'maintenance','explicit_pause'
    if enabled not in ['enabled','enabled-runtime']:return 'attention','schedule_disabled_or_unverified'
    if active not in ['active','failed']:return 'attention','schedule_stopped_or_unverified'
    if fresh and active=='active':return 'healthy','guardian_current'
    if running:return 'waiting','guardian_already_running'
    if mode!='recover':return 'attention','observe_only_no_recovery'
    recent=recent_attempts(attempts,now)
    if len(recent)>=3 or (recent and now-max(recent)<900):return 'attention','recovery_budget_or_cooldown'
    return 'attention','refresh_guardian'

def command(args):
    try:p=subprocess.run(args,capture_output=True,text=True,timeout=10)
    except (OSError,subprocess.TimeoutExpired):return 124,''
    return p.returncode,p.stdout.strip()

def recover(run=command):
    # Never enable/reset policy. The caller established active/failed eligibility.
    timer_rc,_=run(['systemctl','start','--no-block',UNIT+'.timer'])
    if timer_rc:return False
    service_rc,_=run(['systemctl','start','--no-block',UNIT+'.service'])
    return service_rc==0

def read_receipt(path):
    try:value=protected_json(path)
    except (OSError,ValueError):return {}
    return value if isinstance(value,dict) else {}

def main(run=command,now=None):
    settings=profile(PROFILE)
    PRIVATE.mkdir(parents=True,exist_ok=True,mode=0o700)
    meta=PRIVATE.lstat()
    if not stat.S_ISDIR(meta.st_mode) or meta.st_uid!=0 or meta.st_mode&0o077:raise ValueError('Unsafe watchdog private directory')
    fd=os.open(PRIVATE/'lock',os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'a') as lock:
        meta=os.fstat(lock.fileno())
        if not stat.S_ISREG(meta.st_mode) or meta.st_uid!=0 or meta.st_mode&0o077:raise ValueError('Unsafe watchdog lock')
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return
        now=time.time() if now is None else now
        data=read_receipt(Path(settings['input_state_dir'])/'coverage-freshness-current.json')
        history_valid=True
        try:attempts=load_attempts(PRIVATE/'attempts.json',now)
        except (OSError,ValueError):history_valid=False;attempts=[]
        _,enabled=run(['systemctl','is-enabled',UNIT+'.timer'])
        _,active=run(['systemctl','is-active',UNIT+'.timer'])
        _,running=run(['systemctl','is-active',UNIT+'.service'])
        if history_valid:
            state,reason=decision(data,now,PAUSE.exists(),enabled,active,attempts,running in ['active','activating','reloading'],settings['mode'])
        else:state,reason='attention','recovery_history_invalid'
        action='none'
        if reason=='refresh_guardian':
            # fsync and atomically reserve before any manager request. Never clear bad history.
            attempts.append(now);atomic_json(PRIVATE/'attempts.json',attempts,0o600)
            action='refresh_queued_awaiting_receipt' if recover(run) else 'refresh_submission_failed'
        out={'available':True,'observed_at':now,'state':state,'reason':reason,'action':action,'supervised_unit':UNIT,'timer_enabled':enabled in ['enabled','enabled-runtime'],'timer_active':active=='active','guardian_observed_at':data.get('observed_at'),'guardian_state':data.get('state'),'policy':{'interval_seconds':60,'evidence_deadline_seconds':180,'cooldown_seconds':900,'max_attempts_per_24h':3,'application_restarts_allowed':False,'baseline_changes_allowed':False,'recovery_enabled':settings['mode']=='recover','disabled_or_stopped_timers_held':True,'recovery_history_valid':history_valid}}
        previous=read_receipt(OUTPUT)
        atomic_json(OUTPUT,out,0o644)
        if previous.get('state')!=state or action!='none':
            run(['logger','-p','daemon.err' if state=='attention' else 'daemon.info','-t','daemon-watchdog-supervision','Collector guardian '+state+'; '+reason+'; '+action])
        return out

if __name__=='__main__':main()
