"""Bounded recovery of explicitly registered failed systemd services.
Never starts intentionally stopped services, bypasses dependencies, or reboots hosts.
"""
import argparse,fcntl,json,os,pathlib,shlex,shutil,subprocess,time

def decision(unit, attempts, now, *, paused=False, updating=False, dependencies_ready=True, capacity_ready=True, failed_seconds=120):
    if paused:return 'paused'
    if updating:return 'update_in_progress'
    if unit.get('ActiveState')!='failed':return 'no_failed_service'
    if unit.get('LoadState')!='loaded' or unit.get('UnitFileState') not in ('enabled','enabled-runtime','static'):return 'not_enabled'
    if unit.get('Result') not in ('exit-code','signal','core-dump','timeout','watchdog','oom-kill','resources','start-limit-hit'):return 'unrecognized_failure'
    if failed_seconds is None:return 'failure_age_unavailable'
    if failed_seconds<120:return 'failure_settling'
    if not dependencies_ready:return 'dependency_unavailable'
    if not capacity_ready:return 'capacity_unavailable'
    recent=[x for x in attempts if 0<=now-x<86400]
    if any(x>now for x in attempts):return 'clock_regressed'
    if len(recent)>=3:return 'daily_budget_exhausted'
    if recent and now-max(recent)<900:return 'cooldown'
    return 'start_failed_service'

def command(args, timeout=20):
    return subprocess.run(args,capture_output=True,text=True,timeout=timeout)

def inspect(unit):
    fields=['Id','LoadState','UnitFileState','ActiveState','SubState','Result','Type','ExecMainExitTimestamp','StateChangeTimestampMonotonic','Requires','Requisite','BindsTo']
    p=command(['systemctl','show',unit,*['--property='+k for k in fields]])
    if p.returncode:raise RuntimeError('Service inspection failed')
    return dict(s.split('=',1) for s in p.stdout.splitlines() if '=' in s)

def dependencies_ready(unit):
    names=set(shlex.split(' '.join(unit.get(k,'') for k in ['Requires','Requisite','BindsTo'])))
    for name in names:
        row=inspect(name)
        if row.get('ActiveState')=='active':continue
        if name.endswith('.service') and row.get('Type')=='oneshot' and row.get('ActiveState')=='inactive' and row.get('Result')=='success' and row.get('ExecMainExitTimestamp'):continue
        return False
    return True

def write(path, value):
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(value));tmp.chmod(0o600)
    with tmp.open('rb') as f:os.fsync(f.fileno())
    os.replace(tmp,path)
    fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)

def record_event(path, event):
    events=json.loads(path.read_text()) if path.exists() else []
    if not isinstance(events,list):raise RuntimeError('Invalid recovery audit history')
    now=event['at']
    events=[x for x in events if 0<=now-x['at']<=30*86400][-1999:]
    events.append(event);write(path,events)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--config',default='/etc/daemon/application-recovery.json');parser.add_argument('--state',default='/var/lib/daemon/application-recovery');args=parser.parse_args()
    config=pathlib.Path(args.config);st=config.stat()
    if st.st_uid!=0 or st.st_mode&0o022:raise RuntimeError('Unsafe recovery policy ownership')
    targets=json.loads(config.read_text())
    import re
    if not targets or len(targets)>10 or len({x['unit'] for x in targets})!=len(targets):raise RuntimeError('Invalid recovery registry')
    for x in targets:
        if not re.fullmatch(r'[a-zA-Z0-9_.@:-]+\.service',x['unit']):raise RuntimeError('Invalid unit')
        if not all(re.fullmatch(r'[a-zA-Z0-9_.@:-]+\.service',u) for u in x.get('blocked_by',[])):raise RuntimeError('Invalid update guard')
    os.umask(0o077);root=pathlib.Path(args.state);root.mkdir(parents=True,exist_ok=True,mode=0o700)
    with (root/'lock').open('a') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return
        history=root/'attempts.json'
        if history.exists():attempts=json.loads(history.read_text()) # Corruption fails closed; never resets budget.
        else:attempts={}
        now=time.time();rows=[]
        for target in targets:
            name=target['unit'];row=inspect(name)
            updating=False;capacity=True;ready=True
            if row.get('ActiveState')=='failed':
                updating=any(inspect(u).get('ActiveState') in ('active','activating','reloading','deactivating') for u in target.get('blocked_by',[]))
                memory=dict(line.split(':',1) for line in pathlib.Path('/proc/meminfo').read_text().splitlines())
                capacity=int(memory['MemAvailable'].split()[0])*1024>=512*1024**2
                for path in target.get('space_paths',['/']):
                    capacity=capacity and pathlib.Path(path).exists() and shutil.disk_usage(path).free>=5*1024**3
                ready=dependencies_ready(row)
            changed=int(row.get('StateChangeTimestampMonotonic') or 0)
            failed_seconds=time.monotonic()-changed/1000000 if changed else None
            now=time.time() # Account for time spent checking this service and its dependencies.
            action=decision(row,attempts.get(name,[]),now,paused=pathlib.Path('/etc/daemon/application-recovery.pause').exists(),updating=updating,dependencies_ready=ready,capacity_ready=capacity,failed_seconds=failed_seconds)
            result={'unit':name,'observed_state':row.get('ActiveState'),'action':action}
            if action=='start_failed_service':
                # Reserve the attempt durably BEFORE any mutation; crash cannot erase this attempt.
                attempts[name]=[x for x in attempts.get(name,[]) if now-x<86400]+[now];write(history,attempts)
                record_event(root/'events.json',{'at':time.time(),'unit':name,'event':'attempt_reserved','failure':row.get('Result')})
                try:
                    p=command(['systemctl','reset-failed',name]);assert p.returncode==0
                    p=command(['systemctl','start',name],timeout=90)
                    after=inspect(name);result.update(start_returncode=p.returncode,after_state=after.get('ActiveState'),application_acceptance='Separate endpoint and workflow evidence required')
                except (subprocess.TimeoutExpired,RuntimeError,AssertionError):result['error']='Recovery attempt failed or timed out; budget retained'
                record_event(root/'events.json',{'at':time.time(),'unit':name,'event':'attempt_result','state':result.get('after_state','unknown'),'start_returncode':result.get('start_returncode'),'error':bool(result.get('error'))})
            rows.append(result)
        out={'observed_at':time.time(),'checks':rows,'policy':{'max_attempts_per_day':3,'cooldown_seconds':900,'reboots':False,'starts_only_failed_services':True},'limit':'Service-state recovery only; does not certify application functionality or recover intentionally stopped services.'}
        write(root/'current.json',out)
        print(json.dumps({'checked':len(rows),'attempted':sum(x['action']=='start_failed_service' for x in rows)}))
if __name__=='__main__':main()
