"""Bounded operations queue; SSH authority stays in a separate worker."""
import json
import fcntl
import os
import time
import uuid
from pathlib import Path

ROOT = Path('/opt/daemon/state/phoenix/operations')
RANGE = {620, 621, 622, 630, 642, 650, 660}
ACTIONS = {'refresh_inventory', 'inspect_guest', 'start_guest', 'shutdown_guest', 'reboot_guest', 'stop_guest', 'configure_guest', 'snapshot_guest', 'backup_guest'}
ACTIONS |= {'enable_reconciliation', 'pause_reconciliation'}
BULK = {'bulk_shutdown_guests','bulk_start_guests'}
LAB_RESET = {'reset_sandbox_targets', 'reset_range_environment'}
ACTIONS |= BULK | LAB_RESET | {'inspect_windows_license','rearm_windows'}
GLOBAL = {'refresh_inventory', 'enable_reconciliation', 'pause_reconciliation'} | BULK | LAB_RESET
MUTATIONS = {'start_guest', 'shutdown_guest', 'reboot_guest', 'stop_guest', 'configure_guest', 'snapshot_guest', 'backup_guest', 'enable_reconciliation', 'pause_reconciliation'} | BULK | LAB_RESET | {'rearm_windows'}

ACTIONS |= {'renew_controller_certificate'}
GLOBAL |= {'renew_controller_certificate'}
MUTATIONS |= {'renew_controller_certificate'}


def targets():
    from infrastructure_inventory import inventory
    return [g for g in inventory().get('guests', []) if g.get('node') == 'forge-01' and g.get('type') == 'qemu' and not g.get('template') and g.get('vmid') != 523]

def bulk_targets():
    from infrastructure_inventory import inventory
    return [g for g in inventory().get('guests',[]) if g.get('node')=='forge-01' and g.get('type')=='qemu' and not g.get('template')]


def catalog(local=False):
    return {'execution_enabled': local, 'access': 'dashboard-operator',
            'actions': [{'id': a, 'mutation': a in MUTATIONS,
                         'available': local or a not in MUTATIONS}
                        for a in sorted(ACTIONS)], 'lifecycle_targets': [g['vmid'] for g in targets()], 'bulk_targets':[g['vmid'] for g in bulk_targets()], 'fixed_resource_policy':True}


def jobs():
    result = []
    for p in sorted(list((ROOT / 'jobs').glob('*.json')) + list((ROOT / 'requests').glob('*.json')), key=lambda x: x.stat().st_mtime, reverse=True)[:60]:
        try:
            result.append(json.loads(p.read_text()))
        except (OSError, ValueError):
            pass
    return {'jobs': result, 'observed_at': time.time()}


def _submit_locked(payload, local=False, request_context=None):
    if not isinstance(payload, dict) or set(payload) - {'action', 'vmid', 'vmids', 'cores', 'memory'}:
        raise ValueError('Unexpected operation fields')
    action = payload.get('action')
    if action not in ACTIONS:
        raise ValueError('Unknown action')
    if action == 'configure_guest':
        if type(payload.get('cores')) is not int or not 1 <= payload['cores'] <= 56 or type(payload.get('memory')) is not int or not 512 <= payload['memory'] <= 131072:
            raise ValueError('Use 1–56 CPU cores and 512–131072 MiB memory')
    elif set(payload) & {'cores', 'memory'}:
        raise ValueError('Resource fields are only accepted for configuration')
    vmid = payload.get('vmid')
    selected=payload.get('vmids')
    if action in BULK:
        if not isinstance(selected,list) or not selected or len(selected)>100 or any(type(v) is not int for v in selected) or len(set(selected))!=len(selected):raise ValueError('Choose 1–100 unique VM IDs')
        if set(selected)-{g['vmid'] for g in bulk_targets()}:raise PermissionError('Bulk selection includes an unavailable guest or template')
    elif 'vmids' in payload:raise ValueError('Multiple VM IDs are only accepted for bulk lifecycle actions')
    if action not in GLOBAL and (type(vmid) is not int or not 100 <= vmid <= 999999):
        raise ValueError('A valid VM ID is required')
    if action in MUTATIONS:
        if not local:
            raise PermissionError('Sign in to control machines')
        if action not in GLOBAL and vmid not in {g['vmid'] for g in targets()}:
            raise PermissionError('Target is unavailable, a template, or the Phoenix controller')
    if action in {'inspect_windows_license','rearm_windows'}:
        g=next((g for g in targets() if g['vmid']==vmid),None)
        if not g or g.get('status')!='running' or not str(g.get('config',{}).get('ostype','')).startswith('win'):raise PermissionError('Choose a running Windows guest, excluding templates and the controller')
    directory = ROOT / 'requests'
    directory.mkdir(parents=True, exist_ok=True)
    # History display is bounded; safety checks must include every unfinished task.
    pending = []
    for path in list(directory.glob('*.json')) + list((ROOT / 'jobs').glob('*.json')):
        try:
            j = json.loads(path.read_text())
            if not isinstance(j, dict) or not {'status', 'action', 'id'} <= j.keys():
                raise ValueError('Invalid job record')
            pending.append(j)
        except (OSError, ValueError):
            raise ValueError('Operation history could not be verified; inspect the queue before retrying')
    active = {'queued', 'running', 'submitted'}
    def scope(a, v, vs):
        if a in BULK:
            return set(vs or [])
        if a in GLOBAL:
            return None  # Global mutations can affect several machines.
        return {v}
    affected = scope(action, vmid, selected)
    now = time.time()
    for previous in pending:
        same = previous['action'] == action and previous.get('vmid') == vmid and set(previous.get('vmids') or []) == set(selected or [])
        if previous['status'] in active:
            if same:
                raise ValueError('This operation is already queued, running, or awaiting Proxmox completion')
            if action in MUTATIONS and previous['action'] in MUTATIONS:
                prior_scope = scope(previous['action'], previous.get('vmid'), previous.get('vmids'))
                if affected is None or prior_scope is None or affected.intersection(prior_scope):
                    raise ValueError('Another operation is changing this target; wait for its completion')
        if same and action in MUTATIONS and previous['status'] == 'succeeded':
            remaining = 60 - (now - float(previous.get('finished_at') or previous.get('created_at') or 0))
            if remaining > 0:
                raise ValueError('This action just completed; wait %d seconds before repeating it' % (int(remaining) + 1))
    if sum(j['status'] in active for j in pending) >= 8:
        raise ValueError('Operation queue is full, including tasks awaiting completion')
    job = {'id': uuid.uuid4().hex, 'action': action, 'vmid': vmid,
           'status': 'queued', 'created_at': time.time(),
           'authorization': 'dashboard-operator' if local else 'read-only-dashboard',
           'expires_at': time.time() + 300}
    if request_context is not None:
        job['request_context'] = request_context
    if action in BULK:
        job['vmids']=selected
        job['expected_names']={str(g['vmid']):g['name'] for g in bulk_targets() if g['vmid'] in selected}
    if action in MUTATIONS and action not in GLOBAL:
        if action == 'configure_guest':
            job['cores'], job['memory'] = payload['cores'], payload['memory']
            g=next(g for g in targets() if g['vmid']==vmid)
            if payload['cores']!=int(g['config'].get('cores',1)) or payload['memory']!=int(g['config'].get('memory',512)):raise PermissionError('Machine specifications are pinned; automatic or dashboard resizing is disabled')
        job['expected_name'] = next(g['name'] for g in targets() if g['vmid'] == vmid)
    if action in {'inspect_windows_license','rearm_windows'}:job['expected_name']=next(g['name'] for g in targets() if g['vmid']==vmid)
    path = directory / (job['id'] + '.json')
    temporary = directory / ('.' + job['id'] + '.pending')
    try:
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o640)
        with os.fdopen(fd, 'w') as f:
            json.dump(job, f)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
    return job


def submit(payload, local=False, request_context=None):
    # Serialize validation and publication across HTTP threads/processes.
    ROOT.mkdir(parents=True, exist_ok=True)
    fd = os.open(ROOT / '.submission.lock', os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return _submit_locked(payload, local, request_context)
