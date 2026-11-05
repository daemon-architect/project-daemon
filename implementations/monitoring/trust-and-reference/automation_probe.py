"""Read-only scheduled-workflow inspection. Does not expose command lines or logs."""
import datetime,json,math,pathlib,re,stat,subprocess,sys,time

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

"""Strict aggregate-only management boundary for native provenance context."""
import math

def provenance_context_evidence(value,now):
 def stamp(n,age=36*3600):return type(n) in [int,float] and math.isfinite(n) and 0<=now-n<=age
 try:
  if not isinstance(value,dict) or value.get('schema_version')!=1 or value.get('baseline_accepted') is not False or not stamp(value.get('observed_at')):raise ValueError()
  out={'available':True,'observed_at':value['observed_at'],'baseline_accepted':False}
  for key in ['certificate_retirement','publisher_layout']:
   row=value[key]
   if not isinstance(row,dict) or row.get('baseline_accepted') is not False:raise ValueError()
   state=row.get('state')
   if state=='review_required':out[key]={'state':state};out['available']=False;continue
   if state=='not_applicable' and key=='publisher_layout':out[key]={'state':state};continue
   if not stamp(row.get('observed_at')):raise ValueError()
   if key=='certificate_retirement':
    counts={'retired_paths':175,'historical_pem_matches':35,'associated_hash_aliases':140}
    if state!='signed_package_retirement' or any(type(row.get(k)) is not int or row[k]!=n for k,n in counts.items()) or any(row.get(k) is not True for k in ['current_trust_packages_verified','completed_upgrade_verified','original_baseline_unchanged']):raise ValueError()
    out[key]={'state':state,'observed_at':row['observed_at'],**counts}
   else:
    counts={'runtime_matches':512,'updater_missing':242}
    if state!='native_update_layout_consistent' or any(type(row.get(k)) is not int or row[k]!=n for k,n in counts.items()) or not stamp(row.get('reference_observed_at'),48*3600) or not stamp(row.get('update_log_modified_at'),10*365*86400):raise ValueError()
    out[key]={'state':state,'observed_at':row['observed_at'],'reference_observed_at':row['reference_observed_at'],'update_log_modified_at':row['update_log_modified_at'],**counts}
  return out
 except (KeyError,TypeError,ValueError,OverflowError,AttributeError):return {'available':False}

"""Whitelist current configuration facts; no names, raw diagnostics or credentials."""
import math
REASONS=frozenset({'unit_path_invalid', 'account_metadata_missing', 'saved_boot_entry_missing', 'unit_inventory_changed', 'antivirus_update_owner_unavailable', 'unsafe_unit_permissions', 'local_unit_inventory_excess', 'boot_environment_unreadable', 'native_check_unavailable', 'antivirus_definitions_stale_or_future', 'configuration_changed', 'unit_load_unavailable', 'manager_definition_stale', 'antivirus_definition_age_unknown', 'unit_inventory_unavailable', 'boot_environment_schema_changed', 'unreviewed_antivirus_configuration', 'unit_type_invalid', 'account_file_permissions_review', 'unsafe_configuration_file', 'unit_inventory_invalid', 'saved_boot_entry_unsafe', 'boot_environment_incomplete', 'antivirus_configuration_invalid', 'unit_definition_review'})

def configuration_evidence(value,now):
 def stamp(n):return type(n) in [int,float] and math.isfinite(n) and 0<=now-n<=36*3600
 def count(n,low,high):return type(n) is int and low<=n<=high
 try:
  if not isinstance(value,dict) or value.get('schema_version')!=1 or value.get('baseline_accepted') is not False or value.get('historical_changes_approved') is not False or value.get('state') not in ['passed','review_required'] or not stamp(value.get('observed_at')):raise ValueError()
  out={'available':True,'observed_at':value['observed_at'],'baseline_accepted':False,'historical_changes_approved':False,'state':value['state']}
  for key in ['units','antivirus','account_permissions','boot_metadata']:
   row=value[key]
   if not isinstance(row,dict) or not stamp(row.get('observed_at')):raise ValueError()
   state=row.get('state')
   if state=='review_required':
    if row.get('reason') not in REASONS:raise ValueError()
    out[key]={'state':state,'observed_at':row['observed_at'],'reason':row['reason']};out['available']=False;continue
   if state!='passed':raise ValueError()
   if key=='units':
    if not count(row.get('unit_definitions'),1,200) or not count(row.get('local_fragments'),row['unit_definitions'],2000) or row.get('manager_reload_required') is not False:raise ValueError()
    keys=['unit_definitions','local_fragments']
   elif key=='antivirus':
    if not count(row.get('checks_per_day'),1,24) or not count(row.get('signature_age_seconds'),0,48*3600) or row.get('update_daemon_active_enabled') is not True or row.get('official_mirror') is not True:raise ValueError()
    keys=['checks_per_day','signature_age_seconds']
   elif key=='account_permissions':
    if not count(row.get('protected_account_files'),4,6) or row.get('credential_values_read') is not False:raise ValueError()
    keys=['protected_account_files']
   else:
    if type(row.get('boot_success_marker')) is not int or row['boot_success_marker'] not in [0,1] or type(row.get('boot_indeterminate_present')) is not bool or row.get('saved_entry_present') is not True or row.get('boot_configuration_changed') is not False:raise ValueError()
    keys=['boot_success_marker','saved_entry_present']
   out[key]={'state':state,'observed_at':row['observed_at'],**{k:row[k] for k in keys}}
  if (out['state']=='passed')!=out['available']:raise ValueError()
  return out
 except (KeyError,TypeError,ValueError,OverflowError,AttributeError):return {'available':False,'state':'review_required'}

"""Strict aggregate projections for public-trust and verification readiness."""
import math,re

def trust_evidence(value,now,report):
 def count(n,limit=20000):return type(n) is int and 0<=n<=limit
 def stamp(n):return type(n) in [int,float] and math.isfinite(n) and 0<=now-n<=36*3600
 try:
  if not isinstance(value,dict) or value.get('schema')!='daemon.trust-policy.v1' or value.get('available') is not True or not stamp(value.get('observed_at')) or value.get('baseline_accepted') is not False or value.get('system_trust_changed') is not False or value.get('baseline_unchanged') is not True:raise ValueError()
  if value.get('state') not in ['current_policy_verified','review_required'] or value.get('source_report')!=report or not isinstance(report,str) or not re.fullmatch(r'\d{8}T\d{6}Z',report):raise ValueError()
  keys=['unapproved_local_policy_inputs','unapproved_vendor_policy_inputs','local_anchor_count','unrecognized_local_anchor_count','derived_certificates','missing_historical_trust_paths','missing_paths_still_required','missing_paths_outside_current_policy']
  if not all(count(value.get(k)) for k in keys) or value['missing_paths_still_required']+value['missing_paths_outside_current_policy']!=value['missing_historical_trust_paths']:raise ValueError()
  vendor=value['vendor_sources']
  if not count(vendor.get('checked')) or vendor['checked']<3 or not count(vendor.get('mismatches')) or vendor['mismatches']>vendor['checked'] or type(value.get('legacy_policy_link_verified')) is not bool:raise ValueError()
  out={k:value[k] for k in keys};out.update(available=True,state=value['state'],observed_at=value['observed_at'],source_report=report,baseline_accepted=False,system_trust_changed=False,vendor_sources={k:vendor[k] for k in ['checked','mismatches']},legacy_policy_link_verified=value['legacy_policy_link_verified'])
  for k in ['derived_export','compatibility_links']:
   v=value[k]
   if not isinstance(v,dict) or set(v)!={'missing','unexpected','different'} or not all(count(n) for n in v.values()):raise ValueError()
   out[k]={n:v[n] for n in ['missing','unexpected','different']}
  clean=out['legacy_policy_link_verified'] and not vendor['mismatches'] and not any(out[k] for k in ['unapproved_local_policy_inputs','unapproved_vendor_policy_inputs','unrecognized_local_anchor_count','missing_paths_still_required']) and not any(sum(out[k].values()) for k in ['derived_export','compatibility_links'])
  if (out['state']=='current_policy_verified')!=clean:raise ValueError()
  return out
 except (KeyError,TypeError,ValueError,AttributeError,OverflowError):return {'available':False,'state':'unavailable'}

def readiness_evidence(value,now):
 states={'ready','evidence_current','blocked_security_review','waiting_signatures','waiting_resources','retry_budget','retry_cooldown'}
 try:
  if not isinstance(value,dict) or value.get('schema')!='daemon.reference-readiness.v1' or value.get('available') is not True or value.get('baseline_accepted') is not False or value.get('state') not in states:raise ValueError()
  t=value.get('observed_at')
  if type(t) not in [int,float] or not math.isfinite(t) or not 0<=now-t<=3600:raise ValueError()
  exact={'attempt_budget_per_24h':3,'retry_cooldown_seconds':7200,'signature_age_limit_seconds':172800,'refresh_after_seconds':79200}
  if any(type(value.get(k)) is not int or value[k]!=v for k,v in exact.items()) or type(value.get('recent_attempts')) is not int or not 0<=value['recent_attempts']<=3:raise ValueError()
  return {'available':True,'state':value['state'],'observed_at':t,'recent_attempts':value['recent_attempts'],**exact,'check_interval_seconds':900,'jitter_seconds':120,'baseline_accepted':False}
 except (KeyError,TypeError,ValueError,AttributeError,OverflowError):return {'available':False,'state':'unavailable'}

def native_integrity_evidence(value, observed, source, now):
    """Forward only bounded aggregate validation, never private paths or tool output."""
    try:
        categories={'package_matches','package_configuration_differences','generated_policy_differences','generated_conversion_cache_differences','other_package_differences','unowned_present','unowned_missing','metadata_review','generated_review','other_review'}
        metadata={'world_writable_regular_files','unowned_privileged_regular_files','unowned_capability_files','unexpected_missing_paths','metadata_unavailable'}
        checks={'selinux','nginx','accounts','groups'}
        assert isinstance(value,dict) and value.get('schema_version')==1 and value.get('baseline_changed') is False and value.get('state')=='review_required'
        at=float(value['observed_at']);assert math.isfinite(at) and 0<=now-at<=36*3600 and source<=at and abs(at-observed)<=120
        valid_count=lambda n:isinstance(n,int) and not isinstance(n,bool) and 0<=n<=20000
        assert valid_count(value['entries']) and isinstance(value['categories'],dict) and set(value['categories'])==categories and isinstance(value['metadata'],dict) and set(value['metadata'])==metadata
        assert all(valid_count(n) for n in list(value['categories'].values())+list(value['metadata'].values())) and sum(value['categories'].values())==value['entries']
        rows=value['checks'];assert isinstance(rows,list) and len(rows)==4 and all(isinstance(r,dict) for r in rows) and {r['id'] for r in rows}==checks
        assert all(r['state'] in {'pass','warning','fail','unavailable','not_applicable','observer_required'} and valid_count(r['warning_count']) and (r['state'] not in {'not_applicable','observer_required'} or r['id']=='nginx') for r in rows)
        return {'available':True,'observed_at':at,'entries':value['entries'],'categories':value['categories'],'metadata':value['metadata'],'checks':[{k:r[k] for k in ['id','state','warning_count']} for r in rows],'baseline_changed':False,'provenance_context':provenance_context_evidence(value.get('provenance_context'),now),'configuration_validation':configuration_evidence(value['configuration_validation'],now) if 'configuration_validation' in value else None,'trust_policy':trust_evidence(value['trust_policy'],now,__import__('datetime').datetime.fromtimestamp(source,__import__('datetime').timezone.utc).strftime('%Y%m%dT%H%M%SZ')) if 'trust_policy' in value else None}
    except (KeyError,TypeError,ValueError,AssertionError,OverflowError):return {'available':False}

def run_nginx_validation(args):
    try:return subprocess.run(args,capture_output=True,text=True,timeout=10).returncode
    except (OSError,subprocess.TimeoutExpired):return None

def complete_nginx_validation(evidence,run=run_nginx_validation):
    value=evidence.get('validation',{})
    if not value.get('available'):return evidence
    for row in value['checks']:
        if row['id']=='nginx' and row['state']=='observer_required':
            rc=run(['/usr/sbin/nginx','-t'])
            row.update(state='pass' if rc==0 else 'unavailable' if rc is None else 'fail',warning_count=0 if rc==0 else 1,observed_at=time.time())
    return evidence

def native_integrity_findings(evidence):
    if not evidence.get('available'):return []
    out=[]
    if evidence.get('status')=='review_required' and type(evidence.get('entries')) is int and evidence['entries']>0 and evidence.get('baseline_changed') is False:
        out.append({'unit':'daemon-aide-check.service','kind':'security_finding','reason':'Dated integrity differences still require review; baseline unchanged'})
    value=evidence.get('validation',{})
    if not value.get('available'):
        return out+[{'unit':'daemon-integrity-triage.service','kind':'integrity_evidence','reason':'Native integrity validation missing, invalid or stale; no clean state inferred'}]
    current=value.get('configuration_validation')
    if current is not None and (current.get('available') is not True or current.get('state')!='passed'):
        out.append({'unit':'daemon-integrity-triage.service','kind':'security_finding','reason':'Current configuration validation needs review; baseline unchanged'})
    trust=value.get('trust_policy')
    if trust is not None and (trust.get('available') is not True or trust.get('state')!='current_policy_verified'):
        out.append({'unit':'daemon-integrity-triage.service','kind':'security_finding','reason':'Current public trust policy needs review; original baseline unchanged'})
    if value['metadata']['metadata_unavailable']:
        return out+[{'unit':'daemon-integrity-triage.service','kind':'integrity_evidence','reason':'Some integrity metadata could not be inspected; review remains incomplete'}]
    risks=sum(value['metadata'][key] for key in ['world_writable_regular_files','unowned_privileged_regular_files','unowned_capability_files','unexpected_missing_paths'])
    failed=any(row['state'] in ['fail','unavailable','observer_required'] for row in value['checks'])
    if risks or failed:
        out.append({'unit':'daemon-integrity-triage.service','kind':'security_finding','reason':'Native integrity checks report configuration or file-metadata risks; baseline unchanged'})
    return out

def merge_integrity_findings(issues,evidence):
    out=list(issues)
    for finding in native_integrity_findings(evidence):
        if not any(item.get('unit')==finding['unit'] and item.get('kind')==finding['kind'] for item in out if isinstance(item,dict)):
            out.append(finding)
    return out

# Functions embedded into the existing read-only management probe.
import math

def provenance_evidence(value,now):
    try:
        if value.get('schema_version')!=1 or value.get('baseline_accepted') is not False:raise ValueError()
        stamp=value['observed_at'];valid_stamp=lambda n:type(n) in [int,float] and math.isfinite(n) and 0<=now-n<=36*3600
        if not valid_stamp(stamp):raise ValueError()
        apps=value['apps']
        if not isinstance(apps,list) or len(apps)!=3 or {r.get('app') for r in apps}!={'Sonarr','Radarr','Prowlarr'}:raise ValueError()
        out=[]
        for row in apps:
            app=row['app'];at=row.get('observed_at');state=row.get('state')
            if not valid_stamp(at) or state=='unavailable':out.append({'app':app,'available':False,'state':'unavailable'});continue
            if state not in ['matches_reference','review_required']:raise ValueError()
            counts=row['counts'];keys={'matches','different','missing','unreadable','unexpected'}
            if set(counts)!=keys or any(type(v) is not int or not 0<=v<=20000 for v in counts.values()):raise ValueError()
            version=row['version_components']
            if not isinstance(version,list) or len(version)!=4 or any(type(v) is not int or not 0<=v<100000000 for v in version):raise ValueError()
            if row.get('reference_antivirus_passed') is not True or row.get('baseline_changed') is not False:raise ValueError()
            if type(row.get('signature_age_seconds')) not in [int,float] or not math.isfinite(row['signature_age_seconds']) or not 0<=row['signature_age_seconds']<=48*3600:raise ValueError()
            matched=row['aide_paths_matching_reference']
            if type(matched) is not int or not 0<=matched<=counts['matches']:raise ValueError()
            clean=not sum(v for k,v in counts.items() if k!='matches')
            if (state=='matches_reference')!=clean:raise ValueError()
            out.append({'app':app,'available':True,'observed_at':at,'state':state,'version_components':version,'counts':counts,'aide_paths_matching_reference':matched,'reference_antivirus_passed':True,'baseline_changed':False})
        return {'available':all(x['available'] for x in out),'observed_at':stamp,'apps':out,'baseline_accepted':False}
    except (KeyError,TypeError,ValueError,OverflowError,AttributeError):return {'available':False,'apps':[],'baseline_accepted':False}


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
        out={'available':valid,'observed_at':observed if math.isfinite(observed) else None,
                'report_date':value['report_date'],'source_age_seconds':round(source_age),
                'status':value['status'],'entries':value.get('entries'),'counts':value.get('counts'),
                'baseline_changed':value.get('baseline_changed'),
                'validation':native_integrity_evidence(value.get('validation'),observed,source,now)}
        marker=pathlib.Path('/usr/local/sbin/daemon-media-provenance')
        if marker.is_file():
            try:
                path=pathlib.Path('/var/lib/daemon/app-provenance/current.json');s=path.lstat()
                if not stat.S_ISREG(s.st_mode) or s.st_uid!=0 or s.st_mode&0o022 or s.st_size>65536:raise ValueError()
                out['application_provenance']=provenance_evidence(json.loads(path.read_text()),now)
                ready=path.parent/'readiness-current.json'
                if ready.exists():
                    st=ready.lstat()
                    if not stat.S_ISREG(st.st_mode) or st.st_uid!=0 or st.st_mode&0o022 or st.st_size>65536:raise ValueError()
                    out['application_provenance']['readiness']=readiness_evidence(json.loads(ready.read_text()),now)
            except (OSError,ValueError):out['application_provenance']={'available':False,'apps':[],'baseline_accepted':False}
        return out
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

def boot_recovery_evidence(value,now):
    """Only bounded native decisions; never forward arbitrary receipt fields."""
    try:
        stamp=float(value['observed_at']);state=value['state'];checks=value['checks'];policy=value['policy']
        allowed={100,501,521,522,523,525,529,531,532,540,541}
        states={'running','configuration_changed','power_state_unavailable','autostart_disabled','maintenance_hold','administrative_history_unavailable','administrative_stop','stopped_after_running','guest_locked','waiting_for_quorum','native_startup_in_progress','retry_limit','retry_cooldown','eligible','waiting_for_storage','guard_changed','recovered','start_failed','queued'}
        assert value.get('available') is True and math.isfinite(stamp) and 0<=now-stamp<=180
        assert state in {'healthy','waiting','attention','maintenance','checking'} and isinstance(checks,list) and len(checks)<=11
        assert (state=='checking' or len(checks)==11) and len({r['vmid'] for r in checks})==len(checks)
        assert all(r['vmid'] in allowed and r['state'] in states and isinstance(r['name'],str) and 0<len(r['name'])<=160 for r in checks)
        assert all(policy.get(k) is False for k in ['reboots_allowed','force_stop_allowed','quorum_changes_allowed'])
        if state=='healthy':assert all(r['state'] in ['running','recovered','autostart_disabled','administrative_stop','stopped_after_running'] for r in checks)
        events=value.get('events',[]);assert isinstance(events,list) and len(events)<=12
        rows=[{k:r[k] for k in ['vmid','name','state','message','action','observed_power'] if k in r} for r in checks]
        history=[{k:r[k] for k in ['at','name','event'] if k in r} for r in events if r.get('event') in ['recovered','start_failed']]
        return {'available':True,'observed_at':stamp,'state':state,'checks':rows,'events':history,'cadence_seconds':60,'start_attempt_count':value.get('start_attempt_count',0)}
    except (KeyError,TypeError,ValueError,AssertionError,OverflowError):return {'available':False,'state':'unknown'}

def archive_sync_evidence(value,now):
    try:
        stamp=float(value['observed_at']);state=value['state'];last=value.get('last_completion_at')
        assert value.get('available') is True and math.isfinite(stamp) and 0<=now-stamp<=2700
        assert state in ['healthy','copying','waiting_storage','failed'] and isinstance(value.get('source_verified'),bool)
        assert isinstance(value.get('exit_status'),int) and 0<=value['exit_status']<=255
        if last is not None:assert math.isfinite(float(last)) and float(last)<=now+5
        if state=='healthy':assert value['source_verified'] is True and value['exit_status']==0 and last is not None and abs(float(last)-stamp)<5
        return {k:value[k] for k in ['available','observed_at','state','message','exit_status','source_verified','step','last_completion_at','cadence_seconds'] if k in value}
    except (KeyError,TypeError,ValueError,AssertionError,OverflowError):return {'available':False,'state':'unknown'}

def bounded_native_receipt(path,evaluate,now):
    try:
        p=pathlib.Path(path);st=p.stat()
        assert st.st_uid==0 and not st.st_mode&0o022 and st.st_size<=131072
        return evaluate(json.loads(p.read_text()),now)
    except (OSError,ValueError,TypeError,AssertionError):return {'available':False,'state':'unknown'}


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
    evidence=complete_nginx_validation(evidence)
    issues=merge_integrity_findings(issues,evidence)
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
    native_boot={};archive_sync={}
    if 'daemon-media-boot-recovery.timer' in timers:
        native_boot=bounded_native_receipt('/var/lib/daemon/enterprise-boot-recovery/current.json',boot_recovery_evidence,time.time())
        if not native_boot.get('available'):
            issues.append({'unit':'daemon-media-boot-recovery.service','kind':'boot_recovery_evidence','reason':'Native Enterprise boot-recovery evidence is missing, invalid or stale'})
        elif native_boot['state'] in ['waiting','attention']:
            issues.append({'unit':'daemon-media-boot-recovery.service','kind':'boot_recovery','reason':'Native boot recovery has waiting or blocked guests; inspect the named dependency decisions'})
    if 'daemon-log-sync.timer' in timers:
        archive_sync=bounded_native_receipt('/var/lib/daemon/log-archive-sync/current.json',archive_sync_evidence,time.time())
        if not archive_sync.get('available'):
            issues.append({'unit':'daemon-log-sync.service','kind':'archive_evidence','reason':'Archive completion evidence is missing, invalid or stale; local logging continues'})
        elif archive_sync['state'] in ['waiting_storage','failed']:
            issues.append({'unit':'daemon-log-sync.service','kind':'archive_recovery','reason':archive_sync.get('message','Archive delivery requires attention')})
        elif archive_sync.get('last_completion_at') is None:
            issues.append({'unit':'daemon-log-sync.service','kind':'archive_completion_pending','reason':'Archive copying is in progress; the first completion receipt has not been recorded'})
    print(json.dumps({'native_boot_recovery':native_boot,'archive_sync':archive_sync,'application_recovery':recovery,'integrity_attribution':evidence,'available':True,'observed_at':time.time(),'issues':issues,'expected_inactive':expected,'timer_count':len(timers),'registered_timer_count':scope['registered_timer_count'],'discovered_timer_count':scope['discovered_timer_count'],'newly_observed_timers':scope['newly_observed_timers'],'timer_scope':'Registered requirements plus currently enabled system timers; user-session timers and cron are outside this probe.','service_count':len(required),'state':'attention' if issues else 'healthy'}))
if __name__=='__main__':main()
