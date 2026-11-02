#!/usr/bin/python3
"""Bounded native boot recovery. Never stops guests, reboots, or changes quorum."""
import fcntl,hashlib,json,os,pathlib,re,subprocess,time
CONFIG=pathlib.Path('/etc/daemon/enterprise-boot-recovery.json')
BASE=pathlib.Path('/var/lib/daemon/enterprise-boot-recovery')
PAUSE=pathlib.Path('/etc/daemon/enterprise-boot-recovery.pause')
ALLOWED=frozenset([100,501,521,522,523,525,529,531,532,540,541])
MEDIA=frozenset([529,531,532])

def decision(*,running,onboot,identity_ok,maintenance,quorate,boot_busy,audit_ok,admin_stopped,seen_running,locked,failed_at,now):
    if not identity_ok:return 'configuration_changed'
    if running:return 'running'
    if not onboot:return 'autostart_disabled'
    if maintenance:return 'maintenance_hold'
    if not audit_ok:return 'administrative_history_unavailable'
    if admin_stopped:return 'administrative_stop'
    if seen_running:return 'stopped_after_running'
    if locked:return 'guest_locked'
    if not quorate:return 'waiting_for_quorum'
    if boot_busy:return 'native_startup_in_progress'
    failures=[x for x in failed_at if 0<=now-x<86400]
    if len(failures)>=3:return 'retry_limit'
    if failures and now-max(failures)<900:return 'retry_cooldown'
    return 'eligible'

MESSAGES={
 'running':'Running; no start action required.',
 'power_state_unavailable':'Current guest power state is unavailable; no start is attempted.',
 'configuration_changed':'Guest name, template status, storage or guard differs from the approved policy.',
 'autostart_disabled':'Automatic startup is disabled; the operator setting is preserved.',
 'maintenance_hold':'Explicit maintenance hold; no guest will be started.',
 'administrative_history_unavailable':'Administrative stop history could not be verified; automatic start is held.',
 'administrative_stop':'A stop or shutdown was requested this boot; it is preserved.',
 'stopped_after_running':'This guest ran during this boot and is now stopped; this boot worker will not restart it.',
 'guest_locked':'A Proxmox guest lock is present; recovery waits.',
 'waiting_for_quorum':'Waiting for normal cluster quorum; votes are never changed.',
 'native_startup_in_progress':'The native Proxmox startup sequence is still running.',
 'retry_limit':'Three failed recovery starts in 24 hours; operator review is required.',
 'retry_cooldown':'Waiting for the 15-minute cooldown after a failed start.',
 'eligible':'Approved automatic startup has not completed this boot.',
 'waiting_for_storage':'Existing storage or encryption guard is not ready; no VM start was attempted.',
 'guard_changed':'The approved pre-start guard changed; review its policy before automatic recovery.',
 'recovered':'Started successfully through the existing Proxmox configuration and guards.',
 'start_failed':'The start did not reach a running state; the failure budget and cooldown apply.',
 'queued':'An earlier guest is being recovered; this guest will be reconsidered next minute.'}

def atomic(path,data,mode=0o600):
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(data,indent=2));tmp.chmod(mode);tmp.replace(path)

def run(args,timeout=30):
    return subprocess.run(args,capture_output=True,text=True,timeout=timeout)

def properties(unit):
    p=run(['systemctl','show',unit,'-p','ActiveState','--value'],10)
    if p.returncode:raise RuntimeError('Unit inspection unavailable')
    return p.stdout.strip()

def verified_policy(path=CONFIG):
    st=path.stat()
    if st.st_uid!=0 or st.st_mode&0o022:raise ValueError('Untrusted policy ownership')
    value=json.loads(path.read_text());rows=value['guests']
    if {r['vmid'] for r in rows}!=ALLOWED or len(rows)!=len(ALLOWED):raise ValueError('Invalid recovery allowlist')
    if any(not isinstance(r['name'],str) or not r['name'] for r in rows):raise ValueError('Missing expected guest name')
    for row in rows:
        if row['vmid'] in MEDIA:
            guard=pathlib.Path(row['guard_path'])
            if guard.parent!=pathlib.Path('/var/lib/vz/snippets') and not str(guard).startswith('/var/lib/daemon/'):
                # Exact local paths are approved during deployment; no arbitrary executable input.
                if not str(guard).startswith('/var/lib/') or guard.name not in ['plex-r10-media-guard.py','media-native-storage-guard.py']:
                    raise ValueError('Unexpected media guard path')
            if not re.fullmatch(r'[0-9a-f]{64}',row['guard_sha256']):raise ValueError('Invalid guard digest')
    return value

def guest_configuration(row):
    p=pathlib.Path('/etc/pve/qemu-server')/(str(row['vmid'])+'.conf')
    text=p.read_text();values={}
    for line in text.splitlines():
        if line.startswith('['):break
        if ':' in line:
            k,v=line.split(':',1);values[k.strip()]=v.strip()
    identity=values.get('name')==row['name'] and values.get('template','0')!='1'
    for key,value in values.items():
        if re.fullmatch(r'(scsi|virtio|sata|ide|efidisk|tpmstate)\d+',key) and 'media=cdrom' not in value:
            identity=identity and value.split(':',1)[0] in row['storage_ids']
    if row['vmid'] in MEDIA:identity=identity and values.get('hookscript')==row['hookscript']
    return {'identity_ok':bool(identity),'onboot':values.get('onboot')=='1','locked':bool(values.get('lock'))}

def administrative_stops():
    p=run(['journalctl','-b','--no-pager','-o','json','--grep',':qm(stop|shutdown):','-n','2000'],25)
    if p.returncode==1 and not p.stdout and not p.stderr:
        # journalctl returns 1 for a clean no-match result. Independently prove
        # this boot's journal is readable before accepting an empty stop set.
        readable=run(['journalctl','-b','--no-pager','-o','json','-n','1'],10)
        if readable.returncode or readable.stderr or not readable.stdout.strip():return None
        try:
            rows=[json.loads(line) for line in readable.stdout.splitlines()]
            if len(rows)!=1 or not isinstance(rows[0],dict) or 'MESSAGE' not in rows[0]:return None
        except (ValueError,TypeError):return None
        return set()
    if p.returncode or p.stderr or len(p.stdout)>2000000:return None
    lines=p.stdout.splitlines()
    if len(lines)>=2000:return None
    stopped=set()
    for line in lines:
        value=json.loads(line);message=value.get('MESSAGE','')
        stopped.update(int(m[1]) for m in re.finditer(r':qm(?:stop|shutdown):(\d+):',message))
    return stopped

def storage_ready(row):
    if row['vmid'] not in MEDIA:return True,'ready'
    p=pathlib.Path(row['guard_path']);st=p.stat()
    if st.st_uid!=0 or st.st_mode&0o022 or hashlib.sha256(p.read_bytes()).hexdigest()!=row['guard_sha256']:
        return False,'guard_changed'
    if row['vmid'] in [531,532]:
        unit='systemd-cryptsetup@daemon\\x2dmedia\\x2dstaging.service'
        if properties(unit)!='active':
            p=run(['systemctl','start',unit],95)
            if p.returncode:return False,'waiting_for_storage'
    p=run([row['guard_path'],str(row['vmid']),'pre-start'],130)
    return (True,'ready') if p.returncode==0 else (False,'waiting_for_storage')

def report_state(rows):
    blocking={'power_state_unavailable','configuration_changed','administrative_history_unavailable','guard_changed','retry_limit','start_failed'}
    waiting={'eligible','waiting_for_storage','waiting_for_quorum','native_startup_in_progress','retry_cooldown','guest_locked','queued'}
    if any(r['state'] in blocking for r in rows):return 'attention'
    if any(r['state'] in waiting for r in rows):return 'waiting'
    if any(r['state']=='maintenance_hold' for r in rows):return 'maintenance'
    return 'healthy'

def main():
    if os.geteuid()!=0:raise PermissionError('Root required')
    BASE.mkdir(parents=True,exist_ok=True,mode=0o755);private=BASE/'private';private.mkdir(mode=0o700,exist_ok=True)
    with (private/'lock').open('a') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return
        cfg=verified_policy();boot=pathlib.Path('/proc/sys/kernel/random/boot_id').read_text().strip();now=time.time()
        try:old=json.loads((private/'state.json').read_text())
        except FileNotFoundError:old={}
        if old.get('boot_id')!=boot:old={'boot_id':boot,'seen_running':[],'failed_starts':old.get('failed_starts',{}),'events':old.get('events',[])}
        old.setdefault('seen_running',[]);old.setdefault('failed_starts',{});old.setdefault('events',[])
        for key, values in list(old['failed_starts'].items()):
            old['failed_starts'][key]=[x for x in values if isinstance(x,(int,float)) and 0<=now-x<86400][-3:]
        out={'available':True,'observed_at':now,'state':'checking','scope':'Approved Enterprise boot starts only; application health is verified separately.','policy':{'cadence_seconds':60,'failed_starts_per_24h':3,'cooldown_seconds':900,'reboots_allowed':False,'force_stop_allowed':False,'quorum_changes_allowed':False},'checks':[],'events':old['events'][-12:]}
        def save():
            out['observed_at']=time.time();atomic(private/'progress.json',out);old['events']=old['events'][-200:];atomic(private/'state.json',old)
            if out['state']!='checking':atomic(BASE/'current.json',out,0o644)
        save()
        p=run(['pvesh','get','/cluster/resources','--type','vm','--output-format','json'],30)
        if p.returncode:raise RuntimeError('Guest inventory unavailable')
        statuses={int(v['vmid']):v.get('status') for v in json.loads(p.stdout) if v.get('node')=='forge-01'}
        p=run(['pvecm','status'],20);quorate=bool(re.search(r'^Quorate:\s+Yes$',p.stdout,re.M))
        busy=properties('pve-guests.service') in ['activating','deactivating'];stops=administrative_stops();maintenance=PAUSE.exists();starts=0;actual_starts=0
        for row in cfg['guests']:
            vm=row['vmid'];now=time.time()
            try:c=guest_configuration(row)
            except (OSError,ValueError,KeyError):c={'identity_ok':False,'onboot':False,'locked':True}
            running=statuses.get(vm)=='running';seen=vm in old['seen_running']
            state=decision(running=running,**c,maintenance=maintenance,quorate=quorate,boot_busy=busy,audit_ok=stops is not None,admin_stopped=vm in (stops or set()),seen_running=seen,failed_at=old['failed_starts'].get(str(vm),[]),now=now)
            if statuses.get(vm) not in ['running','stopped']:state='power_state_unavailable'
            if running and not seen:old['seen_running'].append(vm)
            item={'name':row['name'],'vmid':vm,'state':state,'action':'none','observed_power':'running' if running else statuses.get(vm,'unknown')};out['checks'].append(item);save()
            if state=='eligible':
                if starts>=2:state='queued'
                else:
                    try:ready,reason=storage_ready(row)
                    except (OSError,ValueError,RuntimeError,subprocess.TimeoutExpired):ready,reason=False,'waiting_for_storage'
                    if not ready:state=reason
                    else:
                        # Check administrative intent again after a potentially slow storage preflight.
                        latest=administrative_stops()
                        if latest is None:state='administrative_history_unavailable'
                        elif vm in latest:state='administrative_stop'
                        elif PAUSE.exists():state='maintenance_hold'
                        else:
                            starts+=1;actual_starts+=1;item['action']='start_attempt';save()
                            try:
                                p=run(['qm','start',str(vm)],110)
                                q=run(['qm','status',str(vm)],15)
                                success=p.returncode==0 and q.returncode==0 and q.stdout.strip()=='status: running'
                            except subprocess.TimeoutExpired:success=False
                            state='recovered' if success else 'start_failed'
                            if success:
                                if vm not in old['seen_running']:old['seen_running'].append(vm)
                                item['observed_power']='running'
                            else:old['failed_starts'].setdefault(str(vm),[]).append(time.time())
                            old['events'].append({'at':time.time(),'name':row['name'],'event':state});out['events']=old['events'][-12:]
                            if vm in MEDIA:starts=2
                            elif success:time.sleep(min(int(row.get('up_seconds',0)),30))
            item.update(state=state,message=MESSAGES[state]);save()
        out.update(start_attempt_count=actual_starts,state=report_state(out['checks']) if stops is not None else 'attention',quorate=quorate,maintenance_override=maintenance,administrative_history_available=stops is not None);save()
        print(json.dumps({'state':out['state'],'guests':len(out['checks']),'start_attempts':actual_starts,'cadence_seconds':60}))

if __name__=='__main__':
    try:main()
    except Exception as error:
        if BASE.exists():
            try:atomic(BASE/'current.json',{'available':False,'observed_at':time.time(),'state':'attention','checks':[],'message':'Native recovery inspection failed; no clean recovery is inferred.','error_type':type(error).__name__},0o644)
            except OSError:pass
        raise SystemExit(1)
