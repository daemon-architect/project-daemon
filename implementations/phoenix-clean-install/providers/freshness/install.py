#!/usr/bin/python3
"""Fresh guardian placement; default observation has no recovery authority."""
import argparse
import grp
import hashlib
import json
import os
from pathlib import Path
import re
import stat
from freshness_policy import load_profile

BASE = Path(__file__).resolve().parent
DESTINATIONS = {
    'guardian': 'usr/local/sbin/daemon-coverage-freshness',
    'policy': 'usr/local/lib/daemon/freshness_policy.py',
    'registry': 'usr/local/lib/daemon/monitoring_contracts.py',
    'classifier': 'usr/local/lib/daemon/automation_outcomes.py',
    'service': 'etc/systemd/system/daemon-coverage-freshness.service',
    'timer': 'etc/systemd/system/daemon-coverage-freshness.timer',
    'completion': 'etc/systemd/system/daemon-coverage-freshness.timer.d/70-completion-schedule.conf',
    'calendar': 'etc/systemd/system/daemon-coverage-freshness.timer.d/90-reliable-calendar.conf',
    'hardening': 'etc/systemd/system/daemon-coverage-freshness.service.d/95-guardian-sandbox.conf',
}

def bundle():
    manifest = json.loads((BASE/'SOURCE-MANIFEST.json').read_text())
    result = {}
    for name, row in manifest['runtime'].items():
        path = (BASE/row['source']).resolve()
        if not path.is_relative_to(BASE.parents[3]):
            raise ValueError('Runtime source outside the reviewed checkout')
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != row['sha256']:
            raise ValueError('Runtime source hash mismatch')
        result[name] = raw.decode()
    if set(result) != set(DESTINATIONS):
        raise ValueError('Incomplete guardian runtime')
    return result

def protected_directory(path):
    if path.exists() or path.is_symlink():
        meta = path.lstat()
        if not stat.S_ISDIR(meta.st_mode) or meta.st_uid != 0 or meta.st_mode & 0o022:
            raise ValueError('Unsafe guardian destination directory')

def install(prefix, profile_file, reader_group=None):
    if os.geteuid() != 0:
        raise PermissionError('Root installation is required')
    prefix = Path(prefix)
    if not prefix.is_absolute() or '..' in prefix.parts or not re.fullmatch(r'/[A-Za-z0-9_./-]*', str(prefix)):
        raise ValueError('Use a canonical installation prefix')
    for path in [prefix, *prefix.parents]:protected_directory(path)
    profile = load_profile(Path(profile_file))
    if profile['mode'] != 'observe':
        raise ValueError('Fresh guardian starts in observe mode; accept producers before granting recovery')
    sources = bundle()
    for name in ['guardian', 'policy', 'registry', 'classifier']:compile(sources[name], name, 'exec')
    paths = {name:prefix/path for name,path in DESTINATIONS.items()}
    config = prefix/'etc/daemon/coverage-freshness.json'
    private = prefix/'var/lib/daemon/coverage-freshness'
    state = prefix/'opt/daemon/state/phoenix'
    reader_gid = grp.getgrnam(reader_group).gr_gid if reader_group else None
    for name,path in paths.items():
        if path.exists() or path.is_symlink():
            meta = path.lstat()
            if name not in ['registry','classifier'] or not stat.S_ISREG(meta.st_mode) or meta.st_uid != 0 or meta.st_mode & 0o022 or path.read_text()!=sources[name]:
                raise FileExistsError('Existing guardian or mismatched shared dependency')
    if config.exists() or config.is_symlink() or (private/'attempts.json').exists() or (state/'coverage-freshness-current.json').exists():
        raise FileExistsError('Existing guardian configuration/evidence; fresh placement refused')
    for path in [*[x.parent for x in paths.values()],config.parent,private,state]:
        for directory in [path,*path.parents]:
            protected_directory(directory)
            if directory==prefix:break
    if private.exists() and private.stat().st_mode & 0o077:
        raise ValueError('Recovery history directory must be root-only')
    for path in [*paths.values(),config]:path.parent.mkdir(parents=True,exist_ok=True,mode=0o755)
    private.mkdir(parents=True,exist_ok=True,mode=0o700)
    new_state=not state.exists();state.mkdir(parents=True,exist_ok=True,mode=0o750)
    if new_state and reader_gid is not None:os.chown(state,0,reader_gid)
    for name,path in paths.items():
        if path.exists():continue
        body=sources[name]
        if name=='service':
            body=body.replace('/usr/local/sbin/daemon-coverage-freshness',str(paths['guardian']))
        if name=='hardening':
            body=body.replace('ReadWritePaths=/opt/daemon/state/phoenix /var/lib/daemon/coverage-freshness','ReadWritePaths='+str(state)+' '+str(private))
        mode=0o700 if name=='guardian' else 0o750 if name=='policy' else 0o644
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,mode)
        with os.fdopen(fd,'w') as out:out.write(body)
    fd=os.open(config,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'w') as out:json.dump(profile,out,indent=2);out.write('\n')
    return {'state':'installed_observe_only_not_started','prefix':str(prefix),'recovery_enabled':False,
            'history_seeded':False,'sources_copied':len(paths),'service_or_timer_enabled':False}

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--prefix',default='/');parser.add_argument('--profile',required=True);parser.add_argument('--reader-group');args=parser.parse_args()
    print(json.dumps(install(args.prefix,args.profile,args.reader_group)))
