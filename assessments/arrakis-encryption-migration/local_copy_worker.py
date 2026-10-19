"""Guarded current-snapshot-only copy into a separate encrypted parent. No cutover."""
import fcntl
import json
import os
from pathlib import Path
import signal
import subprocess
import time

BASE = Path('/var/lib/daemon/arrakis-local-encryption')
BASE.mkdir(mode=0o700, parents=True, exist_ok=True)
os.umask(0o077)
lock = (BASE / 'lock').open('w')
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
config = json.loads((BASE / 'config.json').read_text())
POOL = config['pool']
PARENT = config['encrypted_parent']
ROOTS = config['roots']
RESERVE = 2 * 1024**4
state = {'started_at': time.time(), 'state': 'preflight', 'phase': 'encrypted_working_copy',
         'production_paths_changed': False, 'cutover_approved': False, 'completed': 0,
         'total': 0, 'written_stream_bytes': 0}
state['worker_pid'] = os.getpid()
state['worker_start_ticks'] = Path('/proc/self/stat').read_text().rsplit(')', 1)[1].split()[19]
state['boot_id'] = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
children = []


def save():
    state['observed_at'] = time.time()
    p = BASE / 'current.tmp'
    p.write_text(json.dumps(state, indent=2))
    p.chmod(0o600)
    p.replace(BASE / 'current.json')


def cmd(*args, timeout=60):
    result = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError('Native command failed')
    return result.stdout.strip()


def prop(dataset, name):
    return cmd('zfs', 'get', '-Hp', '-o', 'value', name, dataset)


def guard():
    if cmd('zpool', 'list', '-H', '-o', 'health', POOL) != 'ONLINE':
        raise RuntimeError('Source pool unhealthy')
    if int(prop(POOL, 'available')) < RESERVE:
        raise RuntimeError('Pool reserve breached')
    if int(prop(PARENT, 'available')) < 256 * 1024**3:
        raise RuntimeError('Working-copy quota headroom low')
    if prop(PARENT, 'encryption') == 'off' or prop(PARENT, 'keystatus') != 'available':
        raise RuntimeError('Encryption root unavailable')


def interrupted(signum, frame):
    raise InterruptedError('Copy interrupted; retain resumable state')


signal.signal(signal.SIGTERM, interrupted)
signal.signal(signal.SIGINT, interrupted)


def stop_children():
    for process in children:
        if process.poll() is None:
            process.terminate()
    for process in children:
        try:
            process.wait(timeout=20)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=10)
    children.clear()


def verify(source, target, snapshot):
    if prop(source + '@' + snapshot, 'guid') != prop(target + '@' + snapshot, 'guid'):
        raise RuntimeError('Snapshot identity mismatch')
    if prop(target, 'encryptionroot') != PARENT or prop(target, 'readonly') != 'on':
        raise RuntimeError('Destination safety properties mismatch')
    if prop(target, 'receive_resume_token') != '-':
        raise RuntimeError('Partial receive remains')
    for name in ['acltype', 'aclmode', 'aclinherit', 'recordsize', 'compression', 'exec', 'xattr']:
        if prop(source, name) != prop(target, name):
            raise RuntimeError('Filesystem property mismatch: ' + name)


try:
    assert PARENT == POOL + '/encrypted'
    assert len(ROOTS) == len(set(ROOTS)) and all('/' not in r and '@' not in r for r in ROOTS)
    assert config['restore_gate_passed'] and config['key_gate_passed']
    guard()
    plan_path = BASE / 'plan.json'
    if plan_path.exists():
        plan = json.loads(plan_path.read_text())
        assert plan['pool'] == POOL and plan['parent'] == PARENT
        assert plan['roots'] == ROOTS
    else:
        rows = []
        allocated = 0
        for root in ROOTS:
            source = POOL + '/' + root
            for line in cmd('zfs', 'list', '-Hp', '-r', '-t', 'filesystem,volume', '-o', 'name,type,usedbydataset', source).splitlines():
                name, kind, used = line.split('\t')
                assert kind == 'filesystem', 'Unreviewed volume requires separate handling'
                target = PARENT + name[len(POOL):]
                assert subprocess.run(['zfs', 'list', target], capture_output=True).returncode != 0
                assert prop(name, 'encryption') == 'off'
                rows.append({'source': name, 'target': target, 'root': root})
                allocated += int(used)
        assert int(prop(POOL, 'available')) > allocated + RESERVE
        assert int(prop(PARENT, 'available')) > allocated + 256 * 1024**3
        snapshot = 'encrypted-working-' + time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())
        # The recursive snapshots preserve descendants; sends below deliberately omit -R.
        cmd('zfs', 'snapshot', '-r', *[POOL + '/' + r + '@' + snapshot for r in ROOTS], timeout=120)
        for root in ROOTS:
            cmd('zfs', 'hold', '-r', 'daemon-encrypted-working', POOL + '/' + root + '@' + snapshot)
        plan = {'pool': POOL, 'parent': PARENT, 'roots': ROOTS, 'snapshot': snapshot,
                'datasets': rows, 'current_allocation_bytes': allocated}
        plan_path.write_text(json.dumps(plan, indent=2))
        plan_path.chmod(0o600)
    state['total'] = len(plan['datasets'])
    state['current_allocation_bytes'] = plan['current_allocation_bytes']
    snapshot = plan['snapshot']
    base_written = 0
    for index, row in enumerate(plan['datasets']):
        guard()
        source, target = row['source'], row['target']
        state.update(state='copying', current_root=row['root'], dataset_index=index + 1)
        save()
        exists = subprocess.run(['zfs', 'list', target], capture_output=True).returncode == 0
        token = prop(target, 'receive_resume_token') if exists else '-'
        if exists and token == '-':
            verify(source, target, snapshot)
        else:
            arguments = ['zfs', 'send', '-t', token] if token != '-' else ['zfs', 'send', '-p', '-L', '-c', source + '@' + snapshot]
            with (BASE / 'native-errors.log').open('ab') as log:
                sender = subprocess.Popen(arguments, stdout=subprocess.PIPE, stderr=log)
                children.append(sender)
                receiver = subprocess.Popen(['zfs', 'receive', '-u', '-s', '-x', 'encryption', '-x', 'mountpoint', '-o', 'readonly=on', target], stdin=sender.stdout, stdout=log, stderr=log)
                children.append(receiver)
                sender.stdout.close()
                stream_written = 0
                while receiver.poll() is None:
                    guard()
                    try:
                        io = dict(x.split(':', 1) for x in Path('/proc/' + str(sender.pid) + '/io').read_text().splitlines())
                        stream_written = int(io['wchar'])
                    except FileNotFoundError:
                        pass
                    state['written_stream_bytes'] = base_written + stream_written
                    save()
                    time.sleep(10)
                assert sender.wait(timeout=30) == 0 and receiver.returncode == 0, 'Stream failed; partial receive retained'
                children.clear()
                base_written += stream_written
            verify(source, target, snapshot)
        state['completed'] += 1
        save()
    guard()
    state.update(state='READY_FOR_LOCAL_CONTENT_VERIFICATION', finished_at=time.time())
    save()
except Exception as error:
    stop_children()
    state.update(state='STOP', error_type=type(error).__name__, reason=str(error)[:160], stopped_at=time.time())
    save()
    raise SystemExit(1)
