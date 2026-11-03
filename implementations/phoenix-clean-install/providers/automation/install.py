#!/usr/bin/python3
"""Fresh observer placement; no credentials generated/copied and no history seeded."""
import argparse
import grp
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import subprocess
from automation_targets import validate_targets, protected_file

BASE = Path(__file__).resolve().parent
DESTINATIONS = {
    'observer': 'usr/local/sbin/daemon-autonomy-observer',
    'targets_module': 'usr/local/lib/daemon/automation_targets.py',
    'outcomes': 'usr/local/lib/daemon/automation_outcomes.py',
    'probe': 'usr/local/lib/daemon/automation_probe.py',
    'service': 'etc/systemd/system/daemon-autonomy-observer.service',
    'timer': 'etc/systemd/system/daemon-autonomy-observer.timer',
}

def bundle():
    manifest = json.loads((BASE / 'SOURCE-MANIFEST.json').read_text())
    result = {}
    for name, row in manifest['runtime'].items():
        source = (BASE / row['source']).resolve()
        if not source.is_relative_to(BASE.parents[3]):
            raise ValueError('Source outside the reviewed checkout')
        raw = source.read_bytes()
        if hashlib.sha256(raw).hexdigest() != row['sha256']:
            raise ValueError('Runtime source hash mismatch')
        result[name] = raw.decode()
    if set(result) != set(DESTINATIONS):
        raise ValueError('Incomplete runtime sources')
    return result

def valid_prefix(value):
    prefix = Path(value)
    if not prefix.is_absolute() or '..' in prefix.parts or not re.fullmatch(r'/[A-Za-z0-9_./-]*', str(prefix)):
        raise ValueError('Use a canonical absolute installation prefix')
    for path in [prefix, *prefix.parents]:
        if path.exists() and (path.is_symlink() or not path.is_dir()):
            raise ValueError('Unsafe installation prefix')
        if path.exists() and (path.stat().st_uid != 0 or path.stat().st_mode & 0o022):
            raise ValueError('Installation prefix must have protected root-owned parents')
    return prefix

def install(prefix, target_file, reader_group=None):
    if os.geteuid() != 0:
        raise PermissionError('Root installation is required')
    prefix = valid_prefix(prefix)
    protected_file(str(target_file), private=True)
    targets = validate_targets(json.loads(Path(target_file).read_text()), verify_files=True)
    files = bundle()
    for name in ['observer', 'targets_module', 'probe', 'outcomes']:
        compile(files[name], name, 'exec')
    config = prefix / 'etc/daemon/autonomy-targets.json'
    paths = {name: prefix / dest for name, dest in DESTINATIONS.items()}
    for name, path in paths.items():
        if path.exists() or path.is_symlink():
            # The exact shared dependency may already belong to another accepted provider.
            if name not in ['probe', 'outcomes'] or path.is_symlink() or not path.is_file() or path.read_text() != files[name]:
                raise FileExistsError('Existing observer source/unit; use the known-source upgrade')
            protected_file(str(path))
    if config.exists() or config.is_symlink():
        raise FileExistsError('Existing observer configuration; fresh installation refused')
    private = prefix / 'var/lib/daemon/autonomy'
    output = prefix / 'opt/daemon/state/phoenix'
    if (private / 'history.json').exists() or (output / 'automation-current.json').exists():
        raise FileExistsError('Existing observation history; fresh installation refused')
    reader_gid = grp.getgrnam(reader_group).gr_gid if reader_group else None
    for path in [private, output, *[p.parent for p in [*paths.values(), config]]]:
        for directory in [path, *path.parents]:
            if directory.is_symlink():raise ValueError('Unsafe destination directory')
            if directory.exists() and (not directory.is_dir() or directory.stat().st_uid != 0 or directory.stat().st_mode & 0o022):
                raise ValueError('Unsafe destination directory')
            if directory == prefix:break
    # Complete validation precedes placement. Directories are root-owned and code stays read-only.
    for path in [*paths.values(), config]:
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o755)
        for directory in [path.parent, *path.parent.parents]:
            if directory == prefix.parent:
                break
            if directory.is_symlink() or directory.stat().st_uid != 0 or directory.stat().st_mode & 0o022:
                raise ValueError('Unsafe destination directory')
    private.mkdir(parents=True, exist_ok=True, mode=0o700)
    if private.stat().st_mode & 0o077:raise ValueError('Private history directory must be root-only')
    output_exists = output.exists()
    output.mkdir(parents=True, exist_ok=True, mode=0o750)
    if not output_exists and reader_gid is not None:os.chown(output, 0, reader_gid)
    for name, path in paths.items():
        if path.exists():
            continue
        body = files[name]
        if name == 'service':
            body = body.replace('/usr/local/sbin/daemon-autonomy-observer', str(paths['observer']))
            body = body.replace('ReadWritePaths=/opt/daemon/state/phoenix /var/lib/daemon/autonomy',
                                'ReadWritePaths=' + str(output) + ' ' + str(private))
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644 if name in ['service', 'timer'] else 0o750)
        with os.fdopen(fd, 'w') as handle:
            handle.write(body)
    fd = os.open(config, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w') as handle:
        json.dump(targets, handle, indent=2)
        handle.write('\n')
    return {'state': 'installed_not_started', 'targets': len(targets),
            'prefix': str(prefix), 'history_seeded': False, 'credentials_copied': False,
            'service_enabled': False, 'timer_changed': False}

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--prefix', default='/')
    parser.add_argument('--targets', required=True)
    parser.add_argument('--reader-group', help='Existing API read group for a newly created output directory; never changes existing ACLs')
    args = parser.parse_args()
    print(json.dumps(install(args.prefix, args.targets, args.reader_group)))
