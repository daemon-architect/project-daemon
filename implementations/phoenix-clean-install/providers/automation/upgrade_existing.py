#!/usr/bin/python3
"""Known-source producer migration; no timer restart or history/counter rewrite."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
from install import bundle
from automation_targets import validate_targets, protected_file

WORKER_BEFORE = '0864bfe2cde5dcb1d7890847f422a60e2d045047eb594d1af0245af66ab24d3e'
CONFIG_BEFORE = '1d916349d6c7581568423f0ba008d3010dcb08663c77bf6a4db152f29e7ffd71'

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def atomic(path, raw, mode, uid=0, gid=0):
    fd, temporary = tempfile.mkstemp(prefix='.' + path.name + '-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as output:
            os.fchmod(output.fileno(), mode)
            os.fchown(output.fileno(), uid, gid)
            output.write(raw)
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, path)
        directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass

def upgrade():
    if os.geteuid() != 0:
        raise PermissionError('Root installation is required')
    source = bundle()
    worker = Path('/usr/local/sbin/daemon-autonomy-observer')
    config = Path('/etc/daemon/autonomy-targets.json')
    helper = Path('/usr/local/lib/daemon/automation_targets.py')
    after = sha(source['observer'].encode())
    for path in [worker, config]:
        meta = path.lstat()
        if path.is_symlink() or not path.is_file() or meta.st_uid != 0 or meta.st_mode & 0o022:
            raise ValueError('Unsafe existing source/configuration')
    for name, path in [('probe', Path('/usr/local/lib/daemon/automation_probe.py')),
                       ('outcomes', Path('/usr/local/lib/daemon/automation_outcomes.py')),
                       ('service', Path('/etc/systemd/system/daemon-autonomy-observer.service')),
                       ('timer', Path('/etc/systemd/system/daemon-autonomy-observer.timer'))]:
        if path.is_symlink() or path.stat().st_uid != 0 or path.stat().st_mode & 0o022 or path.read_text() != source[name]:
            raise ValueError('Existing dependency changed; stop and review')
    current = worker.read_bytes()
    if sha(current) == after:
        protected_file(str(helper))
        if helper.read_text() != source['targets_module']:
            raise ValueError('Installed target contract mismatch')
        validate_targets(json.loads(config.read_text()), verify_files=True)
        return {'state': 'already_installed', 'changed': False, 'source_sha256': after}
    if sha(current) != WORKER_BEFORE or sha(config.read_bytes()) != CONFIG_BEFORE or helper.exists() or helper.is_symlink():
        raise ValueError('Unknown existing source; no replacement authorized')
    targets = json.loads(config.read_text())
    for target in targets:
        if target.get('address') and not target.get('forced_probe'):
            target['identity_file'] = '/root/.ssh/id_ed25519'
            target['known_hosts'] = '/root/.ssh/known_hosts'
    validate_targets(targets, verify_files=True)
    state = subprocess.check_output(['systemctl', 'show', 'daemon-autonomy-observer.service', '-p', 'ActiveState', '--value'], text=True).strip()
    if state not in ['inactive', 'failed']:
        raise RuntimeError('Wait for the current native observation; do not interrupt it')
    checkpoint = Path('/var/backups/daemon') / ('automation-provider-' + str(time.time_ns()))
    checkpoint.mkdir(mode=0o700)
    for path in [worker, config]:
        shutil.copy2(path, checkpoint / path.name)
        (checkpoint / path.name).chmod(0o600)
    wm = worker.stat()
    cm = config.stat()
    for name in ['observer', 'targets_module']:
        compile(source[name], name, 'exec')
    atomic(helper, source['targets_module'].encode(), 0o750)
    # Old worker tolerates added explicit fields; new worker is installed last.
    atomic(config, (json.dumps(targets, indent=2) + '\n').encode(), cm.st_mode & 0o777, cm.st_uid, cm.st_gid)
    atomic(worker, source['observer'].encode(), wm.st_mode & 0o777, wm.st_uid, wm.st_gid)
    return {'state': 'installed_waiting_for_native_schedule', 'changed': True,
            'source_sha256': after, 'targets': len(targets), 'checkpoint': str(checkpoint),
            'history_changed': False, 'timer_restarted': False, 'server_authentication_changed': False}

if __name__ == '__main__':
    print(json.dumps(upgrade()))
