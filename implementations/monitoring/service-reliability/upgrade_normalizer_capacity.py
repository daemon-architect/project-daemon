#!/usr/bin/python3
"""Atomic, known-source upgrade; the existing native timer loads the worker."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import time

BEFORE = '343ae4105b7f1ddbb8ff2097e792d5f7d9e0aefd5b8e8e061f512c221bbade8a'
AFTER = 'cc177241fc312fc16006156661fea1b914f503304e95890502698912383010a9'
PAGING = 'd4fe1c7f739f21bf9f8a9abfa423c11a0a749fbc9195a677abecb983d60ffd68'
CALENDAR = '6b147fe99d094286a46789abce3d69800e424c805edb904f4250e0f29c47aa60'

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def upgrade(root=Path('/')):
    worker = root / 'usr/local/sbin/daemon-argus-detection-normalizer'
    module = root / 'usr/local/lib/daemon/argus_paging.py'
    calendar = root / 'etc/systemd/system/daemon-argus-detection-normalizer.timer.d/90-reliable-calendar.conf'
    payload = Path(__file__).with_name('argus-normalizer.py').read_bytes()
    if digest(payload) != AFTER:
        raise RuntimeError('Unreviewed capacity payload')
    compile(payload, str(worker), 'exec')
    for path, allowed in [(worker, {BEFORE, AFTER}), (module, {PAGING}), (calendar, {CALENDAR})]:
        meta = path.lstat()
        if not stat.S_ISREG(meta.st_mode) or meta.st_uid != 0 or meta.st_mode & 0o022:
            raise RuntimeError('Unsafe native source metadata')
        if digest(path.read_bytes()) not in allowed:
            raise RuntimeError('Unknown native source; stop and review')
    if digest(worker.read_bytes()) == AFTER:
        return {'state': 'already_installed', 'source_sha256': AFTER, 'changed': False}
    if digest(payload.replace(b'QUERY_SIZE = 1000\nMAX_SEEN = 50000', b'QUERY_SIZE = 100').replace(b'if len(seen_list) > MAX_SEEN:', b'if len(seen_list) > 10000:').replace(b'seen_list = seen_list[-MAX_SEEN:]', b'seen_list = seen_list[-10000:]')) != BEFORE:
        raise RuntimeError('Payload changes more than reviewed batch and dedup capacity')
    state = subprocess.check_output(
        ['systemctl', 'show', 'daemon-argus-detection-normalizer.service', '-p', 'ActiveState', '--value'],
        text=True, stderr=subprocess.PIPE, timeout=10).strip()
    if state not in {'inactive', 'failed'}:
        raise RuntimeError('Wait for the current native collection to finish; do not interrupt it')
    checkpoint = root / 'var/backups/daemon' / ('normalizer-capacity-' + str(time.time_ns()))
    checkpoint.mkdir(parents=True, mode=0o700)
    shutil.copy2(worker, checkpoint / 'worker')
    (checkpoint / 'worker').chmod(0o600)
    meta = worker.stat()
    fd, pending = tempfile.mkstemp(prefix='.normalizer-capacity-', dir=worker.parent)
    try:
        with os.fdopen(fd, 'wb') as output:
            os.fchmod(output.fileno(), stat.S_IMODE(meta.st_mode))
            os.fchown(output.fileno(), meta.st_uid, meta.st_gid)
            output.write(payload)
            output.flush()
            os.fsync(output.fileno())
        if digest(worker.read_bytes()) != BEFORE:
            raise RuntimeError('Native source changed during validation; stop')
        os.replace(pending, worker)
        directory = os.open(worker.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        try:
            os.unlink(pending)
        except FileNotFoundError:
            pass
    return {'state': 'installed_waiting_for_native_schedule', 'changed': True,
            'source_sha256': digest(worker.read_bytes()), 'checkpoint': str(checkpoint),
            'service_restarted': False, 'schedule_changed': False}

if __name__ == '__main__':
    print(json.dumps(upgrade()))
