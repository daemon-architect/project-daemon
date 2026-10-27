"""Read-only scheduled-workflow inspection. Does not expose command lines or logs."""
import datetime,json,math,pathlib,re,subprocess,sys,time

def run(args):
    p=subprocess.run(args,capture_output=True,text=True,timeout=20)
    if p.returncode:raise RuntimeError('Inspection unavailable')
    return p.stdout

def fields(text):
    return [dict(line.split('=',1) for line in block.splitlines() if '=' in line) for block in text.strip().split('\n\n') if block.strip()]

def evaluate(timers, services, failures):
    issues=[]
    for row in timers:
        unit=row.get('Id','unknown')
        if row.get('ActiveState')!='active' or row.get('UnitFileState') not in ('enabled','enabled-runtime','static'):
            issues.append({'unit':unit,'kind':'schedule','reason':'Required schedule is inactive or disabled'})
        elif row.get('SubState')=='elapsed':
            service=next((x for x in services if x.get('Id')==unit.removesuffix('.timer')+'.service'),{})
            boot_only='OnBootUSec=' in row.get('TimersMonotonic','') and not any(v in row.get('TimersMonotonic','') for v in ('OnUnitActiveUSec=','OnUnitInactiveUSec=')) and not row.get('TimersCalendar')
            boot_passed=boot_only and service.get('Result')=='success' and service.get('ExecMainStatus')=='0' and bool(service.get('ExecMainExitTimestamp'))
            if not boot_passed and service.get('ActiveState') not in ('active','activating','reloading'):
                issues.append({'unit':unit,'kind':'schedule','reason':'Elapsed schedule has no running worker'})
    for row in failures:
        unit=row.get('Id','unknown');rc=row.get('ExecMainStatus')
        integrity=unit=='daemon-aide-check.service' and rc in ('1','2','3','4','5','6','7')
        gate=unit=='daemon-seerr-auto-update.service' and row.get('SecurityGateBlocked') is True
        issues.append({'unit':unit,'kind':'security_finding' if integrity else ('security_gate' if gate else 'workflow_failure'),'reason':'Integrity differences require review; baseline unchanged' if integrity else ('Candidate rejected by dependency security audit; installed version unchanged' if gate else 'Scheduled service failed'),'exit_status':rc,'result':row.get('Result'),'last_exit':row.get('ExecMainExitTimestamp')})
    return issues

def integrity_evidence(value, now):
    """Fresh attribution requires both a recent worker and a recent underlying scan."""
    try:
        observed=float(value['observed_at'])
        source=datetime.datetime.strptime(value['report_date'],'%Y%m%dT%H%M%SZ').replace(tzinfo=datetime.timezone.utc).timestamp()
        age=now-observed;source_age=now-source
        valid=(math.isfinite(observed) and 0<=age<=36*3600 and
               0<=source_age<=36*3600 and source<=observed and
               value['status'] in ('review_required','no_differences') and
               value.get('baseline_changed') is False)
        return {'available':valid,'observed_at':observed if math.isfinite(observed) else None,
                'report_date':value['report_date'],'source_age_seconds':round(source_age),
                'status':value['status'],'entries':value.get('entries'),'counts':value.get('counts'),
                'baseline_changed':value.get('baseline_changed')}
    except (KeyError,TypeError,ValueError,OverflowError):
        return {'available':False}

def timer_scope(registered, text, limit=512):
    """Inspect newly enabled timers too; retain registered units if disabled or missing."""
    valid=lambda name: isinstance(name,str) and bool(re.fullmatch(r'[a-zA-Z0-9_.@:-]+\.timer',name))
    if not isinstance(registered,list) or not all(valid(name) for name in registered):
        raise ValueError('Invalid registered timer scope')
    enabled=set()
    for line in text.splitlines():
        if not line.strip():continue
        columns=line.split()
        if len(columns)<2 or not valid(columns[0]) or columns[1] not in ('enabled','enabled-runtime'):
            raise ValueError('Unrecognized enabled timer inventory')
        enabled.add(columns[0])
    timers=sorted(set(registered)|enabled)
    if len(timers)>limit:raise ValueError('Timer scope exceeds inspection bound')
    return {'timers':timers,'registered_timer_count':len(set(registered)),
            'discovered_timer_count':len(enabled),'newly_observed_timers':sorted(enabled-set(registered))}

def main():
    config=json.load(sys.stdin)
    scope=timer_scope(config['timers'],run(['systemctl','list-unit-files','--type=timer','--state=enabled,enabled-runtime','--no-legend','--no-pager']))
    timers=scope['timers'];required=config.get('services',[])
    assert all(re.fullmatch(r'[a-zA-Z0-9_.@:-]+\.(timer|service)',x) for x in timers+required)
    expected=[]
    uptime=float(pathlib.Path('/proc/uptime').read_text().split()[0])
    md_active=bool(re.search(r'^md\S*\s*:',pathlib.Path('/proc/mdstat').read_text(),re.M)) if pathlib.Path('/proc/mdstat').exists() else False
    for policy in config.get('timer_exceptions',[]):
        unit=policy['unit']
        allowed=(policy.get('kind')=='boot_window' and uptime>policy['seconds']) or (policy.get('kind')=='linux_md_absent' and not md_active)
        if unit in timers and allowed:
            expected.append({'unit':unit,'reason':policy['reason']})
    failed=[l.split()[0] for l in run(['systemctl','--failed','--plain','--no-legend','--type=service']).splitlines() if l.strip()]
    units=sorted(set(timers+required+failed+[x.removesuffix('.timer')+'.service' for x in timers]))
    props=['Id','ActiveState','SubState','UnitFileState','Result','ExecMainStatus','ExecMainExitTimestamp','TimersMonotonic','TimersCalendar']
    rows=fields(run(['systemctl','show',*units,*[f'--property={x}' for x in props]])) if units else []
    exceptions={x['unit'] for x in expected}
    timer_rows=[dict(x) for x in rows if x.get('Id') in timers]
    for row in timer_rows:
        if row.get('Id') in exceptions and row.get('UnitFileState')=='enabled':
            row.update(ActiveState='active',SubState='waiting')  # policy exemption, not an observed active state
    for row in rows:
        if row.get('Id')=='daemon-seerr-auto-update.service' and row.get('Id') in failed:
            try:
                receipt=pathlib.Path('/var/lib/daemon/seerr-auto-update/current.json')
                outcome=json.loads(receipt.read_text())
                ended=float(run(['date','--date='+row['ExecMainExitTimestamp'],'+%s']).strip())
                if outcome.get('state')=='security_blocked' and ended<=receipt.stat().st_mtime<=time.time()+5:
                    row['SecurityGateBlocked']=True
            except (OSError,ValueError,KeyError,RuntimeError):pass
    issues=evaluate(timer_rows,rows,[x for x in rows if x.get('Id') in failed])
    for unit in required:
        row=next((x for x in rows if x.get('Id')==unit),{})
        if row.get('ActiveState')!='active':issues.append({'unit':unit,'kind':'service','reason':'Required service is not active'})
    if len([x for x in rows if x.get('Id') in timers])!=len(timers):issues.append({'unit':'registry','kind':'missing','reason':'Required schedule missing from inspection'})
    evidence={}
    p=pathlib.Path('/var/lib/daemon/integrity/triage-current.json')
    if p.exists():
        try:
            evidence=integrity_evidence(json.loads(p.read_text()),time.time())
        except (OSError,ValueError,TypeError):evidence={'available':False}
    if 'daemon-integrity-triage.timer' in timers and not evidence.get('available'):
        issues.append({'unit':'daemon-integrity-triage.service','kind':'integrity_evidence','reason':'Integrity scan or attribution receipt missing, invalid or stale; baseline unchanged'})
    recovery={}
    if 'daemon-application-recovery.timer' in timers:
        try:
            v=json.loads(pathlib.Path('/var/lib/daemon/application-recovery/current.json').read_text())
            age=time.time()-v['observed_at'];checks=v['checks']
            assert -5<=age<=900 and isinstance(checks,list) and checks
            assert all(x['unit'] in required and isinstance(x.get('action'),str) for x in checks)
            policy=json.loads(pathlib.Path('/etc/daemon/application-recovery.json').read_text())
            assert {x['unit'] for x in checks}=={x['unit'] for x in policy}
            audit=pathlib.Path('/var/lib/daemon/application-recovery/events.json')
            events=json.loads(audit.read_text()) if audit.exists() else []
            assert isinstance(events,list) and len(events)<=2000
            recent=[{k:e[k] for k in ['at','unit','event','state','error','start_returncode'] if k in e} for e in events[-10:] if e.get('unit') in required]
            recovery={'available':True,'observed_at':v['observed_at'],'checks':[{k:x[k] for k in ['unit','action','observed_state','after_state'] if k in x} for x in checks],'recent_events':recent}
        except (OSError,ValueError,KeyError,TypeError,AssertionError):
            recovery={'available':False};issues.append({'unit':'daemon-application-recovery.service','kind':'recovery_evidence','reason':'Application recovery receipt missing, invalid or stale'})
    print(json.dumps({'application_recovery':recovery,'integrity_attribution':evidence,'available':True,'observed_at':time.time(),'issues':issues,'expected_inactive':expected,'timer_count':len(timers),'registered_timer_count':scope['registered_timer_count'],'discovered_timer_count':scope['discovered_timer_count'],'newly_observed_timers':scope['newly_observed_timers'],'timer_scope':'Registered requirements plus currently enabled system timers; user-session timers and cron are outside this probe.','service_count':len(required),'state':'attention' if issues else 'healthy'}))
if __name__=='__main__':main()
