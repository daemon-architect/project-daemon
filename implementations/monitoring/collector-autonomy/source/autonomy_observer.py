"""Fixed-inventory, read-only automation observer; no service recovery or guest power actions."""
import concurrent.futures,fcntl,json,os,pathlib,shlex,subprocess,time
import sys
sys.path.insert(0,'/usr/local/lib/daemon')
from automation_outcomes import classify
ROOT=pathlib.Path('/opt/daemon/state/phoenix')
CONFIG=pathlib.Path('/etc/daemon/autonomy-targets.json')
PROBE=pathlib.Path('/usr/local/lib/daemon/automation_probe.py')
PRIVATE=pathlib.Path('/var/lib/daemon/autonomy')

def collect(target, source):
    try:
        args=['python3','-c',source]
        # Probe configuration is embedded as data, never interpreted as shell text.
        code='import io,sys\nsys.stdin=io.StringIO('+repr(json.dumps({'timers':target['timers'],'services':target['services'],'timer_exceptions':target.get('timer_exceptions',[])}))+')\n'+source
        args=['python3','-c',code]
        if target.get('guest_id'):args=['qm','guest','exec',str(int(target['guest_id'])),'--timeout','40','--',*args]
        if target.get('forced_probe'):
            if target.get('guest_id') or not target.get('address'):raise ValueError('Invalid fixed probe transport')
            args=['ssh','-F','/dev/null','-o','BatchMode=yes','-o','IdentitiesOnly=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=5','-o','UserKnownHostsFile='+target['known_hosts'],'-i',target['identity_file'],'root@'+target['address'],'autonomy-probe']
        elif target.get('address'):args=['ssh','-F','/dev/null','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=5','root@'+target['address'],shlex.join(args)]
        p=subprocess.run(args,capture_output=True,text=True,timeout=50)
        if p.returncode or len(p.stdout)>1000000:raise RuntimeError('Probe failed')
        v=json.loads(p.stdout)
        if target.get('guest_id'):
            if v.get('exitcode')!=0:raise RuntimeError('Guest probe failed')
            v=json.loads(v['out-data'])
        if not v.get('available') or not isinstance(v.get('issues'),list) or abs(time.time()-v.get('observed_at',0))>120:raise RuntimeError('Invalid probe')
        return {'name':target['name'],**v}
    except Exception:return {'name':target['name'],'available':False,'state':'unknown','issues':[{'kind':'unavailable','reason':'Read-only probe unavailable; no recovery attempted'}]}

def summarize(rows,previous,now):
    issues=sum(len(x.get('issues',[])) for x in rows)
    all_clear=bool(rows) and all(x.get('available') and x.get('state')=='healthy' for x in rows)
    outcome=classify(rows);healthy=outcome['workflow_healthy']
    contiguous=0<=now-previous.get('observed_at',0)<=900 and previous.get('workflow_state',previous.get('state'))=='healthy'
    since=previous.get('healthy_since') if contiguous and healthy else None
    if healthy and since is None:since=now
    elapsed=max(0,now-since) if since is not None else 0
    return {'available':True,'observed_at':now,'state':'healthy' if all_clear else 'attention','workflow_state':'healthy' if healthy else 'attention','workflow_issue_count':outcome['workflow_issue_count'],'security_finding_count':outcome['security_finding_count'],'observation_scope':'Workflow execution and current evidence; security findings remain visible and need separate acceptance.','hosts':rows,'issue_count':issues,'unavailable_hosts':sum(not x.get('available') for x in rows),'healthy_since':since,'healthy_observation_seconds':elapsed,'observation_target_seconds':604800,'observation_window_met':healthy and elapsed>=604800,'completion':'pending independent acceptance; absence of recorded failures is not proof of restore or application functionality','scope':'Registered Linux Enterprise schedules and service state only; appliance, end-to-end application, backup and security acceptance remain separate checks.'}

def main():
    PRIVATE.mkdir(parents=True,exist_ok=True,mode=0o700)
    with (PRIVATE/'lock').open('a') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return
        targets=json.loads(CONFIG.read_text());assert targets and len({x['name'] for x in targets})==len(targets)
        p=ROOT/'automation-current.json'
        try:previous=json.loads(p.read_text())
        except (OSError,ValueError):previous={}
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(lambda x:collect(x,PROBE.read_text()),targets))
        out=summarize(rows,previous,time.time());tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(out));tmp.chmod(0o644);os.replace(tmp,p)
        # Bounded aggregate history only; no job names, addresses or raw logs in history.
        history=PRIVATE/'history.json'
        try:entries=json.loads(history.read_text())
        except (OSError,ValueError):entries=[]
        entries=[e for e in entries if out['observed_at']-e['at']<=8*86400][-2500:]
        entries.append({'at':out['observed_at'],'issues':out['issue_count'],'unknown':out['unavailable_hosts']})
        tmp=history.with_suffix('.tmp');tmp.write_text(json.dumps(entries));tmp.chmod(0o600);os.replace(tmp,history)
        print(json.dumps({'hosts':len(rows),'issues':out['issue_count'],'unknown':out['unavailable_hosts'],'state':out['state']}))
if __name__=='__main__':main()
