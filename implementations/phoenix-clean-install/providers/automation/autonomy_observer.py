"""Fixed-inventory, read-only automation observer; no service recovery or guest power actions."""
import concurrent.futures,fcntl,json,os,pathlib,shlex,subprocess,time,tempfile
import sys,math
PREFIX=pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0,str(PREFIX/'usr/local/lib/daemon'))
from automation_targets import validate_targets,ssh_options
from automation_outcomes import classify
ROOT=PREFIX/'opt/daemon/state/phoenix'
CONFIG=PREFIX/'etc/daemon/autonomy-targets.json'
PROBE=PREFIX/'usr/local/lib/daemon/automation_probe.py'
PRIVATE=PREFIX/'var/lib/daemon/autonomy'

def collect(target, source):
    try:
        args=['python3','-c',source]
        # Probe configuration is embedded as data, never interpreted as shell text.
        code='import io,sys\nsys.stdin=io.StringIO('+repr(json.dumps({'timers':target['timers'],'services':target['services'],'timer_exceptions':target.get('timer_exceptions',[])}))+')\n'+source
        args=['python3','-c',code]
        if target.get('guest_id'):args=['qm','guest','exec',str(int(target['guest_id'])),'--timeout','40','--',*args]
        if target.get('forced_probe'):
            if target.get('guest_id') or not target.get('address'):raise ValueError('Invalid fixed probe transport')
            args=ssh_options(target)+['autonomy-probe']
        elif target.get('address'):args=ssh_options(target)+[shlex.join(args)]
        p=subprocess.run(args,capture_output=True,text=True,timeout=50)
        if p.returncode or len(p.stdout)>1000000:raise RuntimeError('Probe failed')
        v=json.loads(p.stdout)
        if target.get('guest_id'):
            if v.get('exitcode')!=0:raise RuntimeError('Guest probe failed')
            v=json.loads(v['out-data'])
        stamp=v.get('observed_at') if isinstance(v,dict) else None
        if type(stamp) not in (int,float) or not math.isfinite(stamp) or abs(time.time()-stamp)>120 or v.get('available') is not True or not isinstance(v.get('issues'),list):raise RuntimeError('Invalid probe')
        return {**v,'name':target['name']}
    except Exception:return {'name':target['name'],'available':False,'state':'unknown','issues':[{'kind':'unavailable','reason':'Read-only probe unavailable; no recovery attempted'}]}

def summarize(rows,previous,now):
    issues=sum(len(x.get('issues',[])) for x in rows)
    all_clear=bool(rows) and all(x.get('available') and x.get('state')=='healthy' for x in rows)
    outcome=classify(rows);healthy=outcome['workflow_healthy']
    previous=previous if isinstance(previous,dict) else {}
    stamp=previous.get('observed_at');started=previous.get('healthy_since')
    valid=lambda x:type(x) in (int,float) and math.isfinite(x)
    contiguous=valid(stamp) and 0<=now-stamp<=900 and previous.get('workflow_state',previous.get('state'))=='healthy'
    since=started if contiguous and healthy and valid(started) and 0<started<=stamp else None
    if healthy and since is None:since=now
    elapsed=max(0,now-since) if since is not None else 0
    return {'available':True,'observed_at':now,'state':'healthy' if all_clear else 'attention','workflow_state':'healthy' if healthy else 'attention','workflow_issue_count':outcome['workflow_issue_count'],'security_finding_count':outcome['security_finding_count'],'observation_scope':'Workflow execution and current evidence; security findings remain visible and need separate acceptance.','hosts':rows,'issue_count':issues,'unavailable_hosts':sum(not x.get('available') for x in rows),'healthy_since':since,'healthy_observation_seconds':elapsed,'observation_target_seconds':604800,'observation_window_met':healthy and elapsed>=604800,'completion':'pending independent acceptance; absence of recorded failures is not proof of restore or application functionality','scope':'Registered Linux Enterprise schedules and service state only; appliance, end-to-end application, backup and security acceptance remain separate checks.'}

def atomic_json(path,value,mode):
    if path.is_symlink():raise ValueError('Unsafe observation path')
    fd,pending=tempfile.mkstemp(prefix='.'+path.name+'-',dir=path.parent)
    try:
        with os.fdopen(fd,'w') as output:
            os.fchmod(output.fileno(),mode);json.dump(value,output);output.flush();os.fsync(output.fileno())
        os.replace(pending,path);directory=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(directory)
        finally:os.close(directory)
    finally:
        try:os.unlink(pending)
        except FileNotFoundError:pass

def main():
    PRIVATE.mkdir(parents=True,exist_ok=True,mode=0o700)
    with (PRIVATE/'lock').open('a') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return
        targets=validate_targets(json.loads(CONFIG.read_text()),verify_files=True)
        p=ROOT/'automation-current.json'
        try:previous=json.loads(p.read_text())
        except (OSError,ValueError):previous={}
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(lambda x:collect(x,PROBE.read_text()),targets))
        out=summarize(rows,previous,time.time());atomic_json(p,out,0o644)
        # Bounded aggregate history only; no job names, addresses or raw logs in history.
        history=PRIVATE/'history.json'
        try:entries=json.loads(history.read_text())
        except (OSError,ValueError):entries=[]
        entries=[e for e in entries if out['observed_at']-e['at']<=8*86400][-2500:]
        entries.append({'at':out['observed_at'],'issues':out['issue_count'],'unknown':out['unavailable_hosts']})
        atomic_json(history,entries,0o600)
        print(json.dumps({'hosts':len(rows),'issues':out['issue_count'],'unknown':out['unavailable_hosts'],'state':out['state']}))
if __name__=='__main__':main()
