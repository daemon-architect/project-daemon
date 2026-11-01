#!/usr/bin/env python3
"""Run a fixed action vocabulary. Never accept shell commands from the UI."""
import fcntl
import json
import os
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, '/opt/daemon/phoenix/api')
from operations import ROOT, RANGE, BULK, LAB_RESET
from infrastructure_inventory import publish
from request_intake import claim

SSH = ['ssh', '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes',
       '-o', 'ConnectTimeout=5', 'root@192.168.80.10']
EXPECTED_NAMES = {620:'RANGE-SRV-APP01',621:'RANGE-SRV-DB01',622:'RANGE-SRV-FILE01',630:'RANGE-DMZ-WEB01',642:'RANGE-LNX001',650:'RANGE-RED01',660:'RANGE-SENSOR01'}


def remote(command):
    process = subprocess.run(SSH + [command], capture_output=True, text=True, timeout=45)
    if process.returncode:
        raise RuntimeError('Forge command failed (exit %s)' % process.returncode)
    return process.stdout


def submit_task(path, parameters):
    # The CLI environment waits for task completion; the privileged API environment returns the UPID.
    perl = "use PVE::API2; use PVE::RPCEnvironment; use PVE::Cluster; use JSON; PVE::Cluster::cfs_update(); my $rpc=PVE::RPCEnvironment->init('priv'); $rpc->init_request(); $rpc->set_user('root@pam'); my $uri={}; my ($handler,$info)=PVE::API2->find_handler('POST',$ARGV[0],$uri); die 'Unknown task endpoint' unless $handler && $info; my $param=decode_json($ARGV[1]); my $res=$handler->handle($info,{%$param,%$uri}); print encode_json($res);"
    command = shlex.join(['perl', '-e', perl, path, json.dumps(parameters)])
    upid = json.loads(remote(command))
    if not isinstance(upid, str) or not re.fullmatch(r'UPID:forge-01:[A-Za-z0-9_:@.\-]+', upid):
        raise RuntimeError('Forge task reference was not returned')
    return upid

def save(path, job):
    previous=json.loads(path.read_text()).get('status') if path.exists() else None
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(job, sort_keys=True))
    os.chmod(temporary, 0o640)
    os.replace(temporary, path)
    if job.get('status') in {'succeeded','failed','interrupted'} and previous!=job['status']:
        from datetime import datetime,timezone
        ctx=job.get('request_context') or {}
        print(json.dumps({'timestamp':datetime.now(timezone.utc).isoformat(),'service':'Phoenix','event_action':'operation_completion','event_outcome':job['status'],'operation_action':job['action'],'job_id':job['id'],'request_id':ctx.get('request_id'),'actor':ctx.get('actor','legacy-or-local-operator'),'target_vmid':job.get('vmid'),'message':'Phoenix worker observed operation '+job['status']}),flush=True)



def execute(job):
    action, vmid = job['action'], job.get('vmid')
    if job.get('expires_at', 0) < time.time():
        raise ValueError('Operation expired before execution')
    if action=='renew_controller_certificate':
        if job.get('authorization') not in {'ssh-authenticated-loopback','dashboard-operator'}:raise ValueError('Manual operator authorization is required')
        from controller_certificate import renew
        return renew()
    if action in {'enable_reconciliation', 'pause_reconciliation'}:
        if job.get('authorization') not in {'ssh-authenticated-loopback', 'dashboard-operator'}:
            raise ValueError('Authenticated execution is required')
        policy_path = ROOT.parent / 'lab-policy.json'
        policy = json.loads(policy_path.read_text())
        policy['enabled'] = action == 'enable_reconciliation'
        temporary = policy_path.with_suffix('.worker.tmp')
        temporary.write_text(json.dumps(policy)); os.chmod(temporary, 0o640)
        os.replace(temporary, policy_path)
        return {'reconciliation_enabled': policy['enabled'], 'scope': sorted(RANGE)}
    if action in LAB_RESET:
        if job.get('authorization') not in {'ssh-authenticated-loopback','dashboard-operator'}:
            raise ValueError('Authorized lab reset required')
        group = 'sandbox-targets' if action == 'reset_sandbox_targets' else 'range-full'
        result = json.loads(remote(shlex.join([
            '/usr/bin/python3', '/var/lib/daemon/lab-recovery/forge_lab_recovery.py',
            '--launch', job['id'], group
        ])))
        return {'task_started': True, 'task_kind': 'lab-reset',
                'completion': 'Guarded Sandbox reset started; awaiting Forge verification',
                **result}
    if action in BULK:
        if job.get('authorization') not in {'ssh-authenticated-loopback','dashboard-operator'}:raise ValueError('Authorized bulk execution required')
        selected=job['vmids'];policy_path=ROOT.parent/'lab-policy.json';policy=json.loads(policy_path.read_text());previous=json.loads(json.dumps(policy))
        policy.setdefault('maintenance_holds',{})[job['id']]=selected
        for v in selected:
            if v in RANGE:policy['desired_power'][str(v)]='stopped'
        temporary=policy_path.with_suffix('.bulk.tmp');temporary.write_text(json.dumps(policy));temporary.chmod(0o640);os.replace(temporary,policy_path)
        request={'id':job['id'],'action':'shutdown' if action=='bulk_shutdown_guests' else 'start','vmids':selected,'expected_names':job['expected_names']}
        try:result=json.loads(remote(shlex.join(['python3','/var/lib/daemon/operations/bulk-lifecycle.py','--launch',json.dumps(request)])))
        except Exception:
            # An SSH interruption may follow a successful detached launch. Keep the
            # maintenance hold until Forge evidence resolves that uncertainty.
            probe="from pathlib import Path;print(Path('/var/lib/daemon/operations/bulk/"+job['id']+".request.json').exists())"
            try:launched=remote(shlex.join(['python3','-c',probe])).strip()=='True'
            except Exception:launched=True
            if launched:result={'dispatch_status':'verification-pending'}
            else:
                temporary=policy_path.with_suffix('.bulk.tmp');temporary.write_text(json.dumps(previous));temporary.chmod(0o640);os.replace(temporary,policy_path)
                raise RuntimeError('Forge bulk dispatch failed; original power policy restored')
        return {'task_started':True,'task_kind':'bulk','bulk_job':job['id'],'completion':'Forge dispatch started; awaiting observed completion','force_stop':False,**result}
    if action == 'refresh_inventory':
        snapshot = publish()
        if snapshot.get('error'):
            raise RuntimeError(snapshot['error'])
        return {'inventory_refreshed': True, 'observed_at': snapshot.get('observed_at')}
    if type(vmid) is not int or not 100 <= vmid <= 999999:
        raise ValueError('Invalid target')
    guests = json.loads(remote('pvesh get /cluster/resources --type vm --output-format json'))
    guest = next((g for g in guests if g.get('vmid') == vmid), None)
    if not guest or guest.get('type') != 'qemu' or guest.get('template'):
        raise ValueError('Target is unavailable or is a template')
    if guest.get('node') != 'forge-01':
        raise ValueError('Guest action unavailable: owning host has not passed execution acceptance')
    if action in {'inspect_windows_license','rearm_windows'}:
        if vmid==523 or guest.get('status')!='running':raise ValueError('Windows licensing requires a running eligible guest')
        if guest.get('name')!=job.get('expected_name'):raise ValueError('Windows target identity changed')
        if action=='rearm_windows' and job.get('authorization') not in {'ssh-authenticated-loopback','dashboard-operator'}:raise ValueError('Manual operator authorization is required')
        from windows_license import run as windows_license_run
        return windows_license_run(vmid,action=='rearm_windows',remote)
    if action == 'inspect_guest':
        config = json.loads(remote(f'pvesh get /nodes/forge-01/qemu/{vmid}/config --output-format json'))
        allowed = {'name', 'cores', 'sockets', 'memory', 'ostype', 'agent', 'onboot', 'tags', 'boot'}
        evidence = {'guest': {k: guest.get(k) for k in ['vmid', 'name', 'status', 'pool', 'tags']},
                    'config': {k: v for k, v in config.items() if k in allowed},
                    'interfaces': {k: v for k, v in config.items() if k.startswith('net')},
                    'agent': 'not-tested'}
        if guest.get('status') == 'running':
            try:
                raw = json.loads(remote(f'qm guest cmd {vmid} get-osinfo'))
                evidence['agent'] = 'available'
                evidence['os'] = {k: v for k, v in raw.items() if k in {'name', 'pretty-name', 'version', 'version-id', 'kernel-release'}}
            except Exception:
                evidence['agent'] = 'unavailable'
        return evidence
    if action not in {'start_guest', 'shutdown_guest', 'reboot_guest', 'stop_guest', 'configure_guest', 'snapshot_guest', 'backup_guest'} or vmid == 523:
        raise ValueError('Lifecycle action is outside the allowed range')
    if guest.get('name') != job.get('expected_name', EXPECTED_NAMES.get(vmid)):
        raise ValueError('Target identity differs from the declared lab guest')
    if job.get('authorization') not in {'ssh-authenticated-loopback', 'dashboard-operator'}:
        raise ValueError('Authenticated execution is required')
    if action == 'configure_guest':
        cores, memory = job.get('cores'), job.get('memory')
        current=json.loads(remote(f'pvesh get /nodes/forge-01/qemu/{vmid}/config --output-format json'))
        if cores!=int(current.get('cores',1)) or memory!=int(current.get('memory',512)):raise ValueError('Machine specifications are pinned; resizing is disabled')
        if type(cores) is not int or not 1 <= cores <= 56 or type(memory) is not int or not 512 <= memory <= 131072:
            raise ValueError('Invalid resource configuration')
        if guest.get('status') != 'stopped':
            raise ValueError('Shut down the machine before changing resources')
        remote(f'qm set {vmid} --cores {cores} --memory {memory}')
        config = json.loads(remote(f'pvesh get /nodes/forge-01/qemu/{vmid}/config --output-format json'))
        if int(config.get('cores', 0)) != cores or int(config.get('memory', 0)) != memory:
            raise RuntimeError('Resource change was not verified')
        publish()
        return {'verified': True, 'cores': cores, 'memory_mib': memory, 'machine_state': 'stopped'}
    if action in {'snapshot_guest', 'backup_guest'}:
        if action == 'snapshot_guest':
            name = 'phoenix-' + time.strftime('%Y%m%d-%H%M%S', time.gmtime())
            upid = submit_task(f'/nodes/forge-01/qemu/{vmid}/snapshot', {'snapname': name, 'vmstate': 0})
            return {'task_started': True, 'upid': upid, 'snapshot_name': name, 'completion': 'Track completion in Forge task history; unsupported storage may reject snapshots'}
        upid = submit_task('/nodes/forge-01/vzdump', {'vmid': vmid, 'storage': 'BACKUP', 'mode': 'snapshot', 'compress': 'zstd'})
        return {'task_started': True, 'upid': upid, 'storage': 'BACKUP', 'completion': 'Track completion in Forge task history; this record confirms submission only'}
    policy=json.loads((ROOT.parent/'lab-policy.json').read_text())
    if any(vmid in ids for ids in policy.get('maintenance_holds',{}).values()):raise ValueError('A bulk lifecycle operation is managing this machine')
    if action in {'start_guest','reboot_guest'}:
        remote(shlex.join(['python3','/var/lib/daemon/resource-policy/preflight.py',str(vmid),'--start']))
        config=json.loads(remote(f'pvesh get /nodes/forge-01/qemu/{vmid}/config --output-format json'))
        if 'bridge=vmbr2' in config.get('net0','') or vmid in {103,650,670,700,701,702,703}:remote(shlex.join(['python3','/var/lib/daemon/lab-security/preflight.py',str(vmid)]))
    desired = 'running' if action in {'start_guest', 'reboot_guest'} else 'stopped'
    if action == 'reboot_guest' and guest.get('status') != 'running':
        raise ValueError('Only running machines can reboot')
    policy_path = ROOT.parent / 'lab-policy.json'
    if policy_path.exists() and vmid in RANGE:
        policy = json.loads(policy_path.read_text())
        policy['desired_power'][str(vmid)] = desired
        temporary = policy_path.with_suffix('.worker.tmp')
        temporary.write_text(json.dumps(policy)); os.chmod(temporary, 0o640)
        os.replace(temporary, policy_path)
    if guest.get('status') == desired and action != 'reboot_guest':
        return {'verified': True, 'status': desired, 'changed': False}
    commands = {'start_guest': f'qm start {vmid}', 'shutdown_guest': f'qm shutdown {vmid} --timeout 30', 'stop_guest': f'qm stop {vmid}', 'reboot_guest': f'qm reboot {vmid} --timeout 30'}
    remote(commands[action])
    actual = json.loads(remote(f'pvesh get /nodes/forge-01/qemu/{vmid}/status/current --output-format json'))
    if actual.get('status') != desired:
        raise RuntimeError('Requested state was not verified')
    publish()
    return {'verified': True, 'status': desired, 'changed': True}


def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    with (ROOT.parent / 'control.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        claim(ROOT)
        for path in sorted((ROOT / 'jobs').glob('*.json')):
            job = json.loads(path.read_text())
            if job['status']=='submitted' and job.get('result',{}).get('task_kind')=='lab-reset':
                try:
                    jobid=job['id'];assert re.fullmatch('[a-f0-9]{32}',jobid)
                    source="from pathlib import Path;print(Path('/var/lib/daemon/lab-recovery/jobs/"+jobid+".state.json').read_text())"
                    evidence=json.loads(remote(shlex.join(['python3','-c',source])))
                    job['result']['progress']=evidence
                    if evidence.get('status') in {'succeeded','failed'}:
                        job['status']=evidence['status'];job['finished_at']=time.time();job['result']['completion']='Forge lab reset completion observed'
                        if job['status']=='failed':job['error']=evidence.get('error','Lab reset failed')
                        with (ROOT/'audit.jsonl').open('a') as audit:audit.write(json.dumps(job,sort_keys=True)+'\n')
                    save(path,job)
                except Exception:job['result']['task_status']='verification-unavailable';save(path,job)
                continue
            if job['status']=='submitted' and job.get('result',{}).get('task_kind')=='bulk':
                try:
                    jobid=job['id'];assert re.fullmatch('[a-f0-9]{32}',jobid)
                    source="from pathlib import Path;print(Path('/var/lib/daemon/operations/bulk/"+jobid+".state.json').read_text())"
                    evidence=json.loads(remote(shlex.join(['python3','-c',source])))
                    job['result']['progress']=evidence
                    if evidence.get('status') in {'succeeded','failed'}:
                        job['status']=evidence['status'];job['finished_at']=time.time();job['result']['completion']='Forge bulk completion observed'
                        if job['status']=='failed':job['error']=evidence.get('error','Bulk operation failed')
                        policy_path=ROOT.parent/'lab-policy.json';policy=json.loads(policy_path.read_text());policy.get('maintenance_holds',{}).pop(jobid,None)
                        if job['action']=='bulk_start_guests':
                            for entry in evidence.get('guests',[]):
                                if entry['vmid'] in RANGE:policy['desired_power'][str(entry['vmid'])]=entry['status']
                        temporary=policy_path.with_suffix('.bulk.tmp');temporary.write_text(json.dumps(policy));temporary.chmod(0o640);os.replace(temporary,policy_path)
                        with (ROOT/'audit.jsonl').open('a') as audit:audit.write(json.dumps(job,sort_keys=True)+'\n')
                    save(path,job)
                except Exception:job['result']['task_status']='verification-unavailable';save(path,job)
                continue
            if job['status'] == 'submitted':
                upid = job.get('result', {}).get('upid')
                try:
                    if not isinstance(upid, str) or not re.fullmatch(r'UPID:forge-01:[A-Za-z0-9_:@.\-]+', upid):
                        raise ValueError('Invalid Forge task reference')
                    result = json.loads(remote('pvesh get /nodes/forge-01/tasks/' + shlex.quote(upid) + '/status --output-format json'))
                    job['result']['task_status'] = result.get('status')
                    if result.get('status') == 'stopped':
                        job['status'] = 'succeeded' if result.get('exitstatus') == 'OK' else 'failed'
                        job['result']['exitstatus'] = result.get('exitstatus')
                        job['result']['completion'] = 'Forge task completion observed'
                        job['finished_at'] = time.time()
                        if job['status'] == 'failed': job['error'] = result.get('exitstatus', 'Forge task failed')
                        with (ROOT / 'audit.jsonl').open('a') as audit: audit.write(json.dumps(job, sort_keys=True) + '\n')
                    save(path, job)
                except Exception:
                    job['result']['task_status'] = 'verification-unavailable'
                    save(path, job)
                continue
            if job['status'] == 'running':
                job.update(status='interrupted', error='Worker interrupted; inspect target before retry', finished_at=time.time())
                save(path, job)
                continue
            if job['status'] != 'queued':
                continue
            job.update(status='running', started_at=time.time())
            save(path, job)
            try:
                result = execute(job)
                job.update(result=result, status='submitted' if result.get('task_started') else 'succeeded')
            except Exception as exc:
                job.update(status='failed', error=str(exc))
            job['finished_at'] = time.time()
            save(path, job)
            with (ROOT / 'audit.jsonl').open('a') as audit:
                audit.write(json.dumps(job, sort_keys=True) + '\n')


if __name__ == '__main__':
    main()
