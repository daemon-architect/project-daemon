"""Local root-owned guardian policy and durable recovery budget; no commands here."""
import json
import math
import os
from pathlib import Path
import stat
import tempfile

SCHEMA = 'daemon.freshness-guardian.v1'

def validate_profile(value):
    if not isinstance(value, dict) or set(value) != {'schema', 'mode', 'input_state_dir'}:
        raise ValueError('Invalid guardian policy structure')
    if value['schema'] != SCHEMA or value['mode'] not in ['observe', 'recover']:
        raise ValueError('Invalid guardian policy mode')
    path = value['input_state_dir']
    if not isinstance(path, str) or not path.startswith('/') or '..' in Path(path).parts or any(c in path for c in ['\n', '\r', '\x00']):
        raise ValueError('Producer state directory must be an explicit absolute path')
    return value

def load_profile(path):
    meta = path.lstat()
    if not stat.S_ISREG(meta.st_mode) or meta.st_uid != 0 or meta.st_mode & 0o077:
        raise ValueError('Guardian policy must be a protected root-only regular file')
    if meta.st_size > 16384:
        raise ValueError('Guardian policy exceeds its bound')
    return validate_profile(json.loads(path.read_text()))

def load_attempts(path, now):
    try:
        meta = path.lstat()
    except FileNotFoundError:
        return {}
    if not stat.S_ISREG(meta.st_mode) or meta.st_uid != 0 or meta.st_mode & 0o022 or meta.st_size > 1024 * 1024:
        raise ValueError('Unsafe guardian recovery history; no recovery submitted')
    try:
        value = json.loads(path.read_text())
    except (OSError, ValueError):
        raise ValueError('Invalid guardian recovery history; no recovery submitted') from None
    if not isinstance(value, dict) or len(value) > 512:
        raise ValueError('Invalid guardian recovery history; no recovery submitted')
    for name, stamps in value.items():
        if not isinstance(name, str) or not 1 <= len(name) <= 128 or not isinstance(stamps, list) or len(stamps) > 2048:
            raise ValueError('Invalid guardian recovery history; no recovery submitted')
        if any(type(x) not in [int, float] or not math.isfinite(x) or not 0 < x <= now for x in stamps):
            raise ValueError('Invalid guardian recovery history; no recovery submitted')
    return value

def recovery_hold(mode, paused, active, enabled):
    if paused:
        return 'maintenance override; automatic refresh held'
    if mode != 'recover':
        return 'observe-only policy; no recovery request permitted'
    if enabled not in ['enabled','enabled-runtime']:
        return 'schedule is not enabled; automatic recovery held'
    if active not in ['active', 'failed']:
        return 'schedule inactive or unverified; automatic recovery held'
    return None

def atomic_bytes(path, raw, mode=0o640, uid=None, gid=None):
    if path.is_symlink():
        raise ValueError('Unsafe guardian state destination')
    fd, pending = tempfile.mkstemp(prefix='.' + path.name + '-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as output:
            os.fchmod(output.fileno(), mode)
            if uid is not None or gid is not None:os.fchown(output.fileno(), -1 if uid is None else uid, -1 if gid is None else gid)
            output.write(raw)
            output.flush()
            os.fsync(output.fileno())
        os.replace(pending, path)
        directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        try:
            os.unlink(pending)
        except FileNotFoundError:
            pass

def atomic_json(path, value, mode=0o640):
    atomic_bytes(path, json.dumps(value, indent=2).encode(), mode)
