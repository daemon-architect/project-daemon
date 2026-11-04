#!/usr/bin/python3
"""Fresh placement or exact known-source entrypoint replacement; starts nothing."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import stat
import tempfile
import time
from host_liveness import read_json,validate,protected

BASE=Path(__file__).resolve().parent
DESTINATIONS={'worker':'usr/local/lib/daemon/host_liveness.py',
              'entrypoint':'opt/daemon/scripts/daemon-health-check.sh',
              'service':'etc/systemd/system/daemon-host-liveness.service'}


def sources():
    m=json.loads((BASE/'SOURCE-MANIFEST.json').read_text());out={}
    if set(m['runtime'])!=set(DESTINATIONS):raise ValueError('Incomplete runtime')
    for name,row in m['runtime'].items():
        p=(BASE/row['source']).resolve()
        if not p.is_relative_to(BASE) or hashlib.sha256(p.read_bytes()).hexdigest()!=row['sha256']:
            raise ValueError('Source mismatch')
        out[name]=p.read_bytes()
    return m,out


def write(path,raw,mode):
    protected(path.parent,directory=True)
    fd,name=tempfile.mkstemp(prefix='.liveness-install-',dir=path.parent)
    try:
        os.fchmod(fd,mode)
        with os.fdopen(fd,'wb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
        os.replace(name,path)
        pfd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(pfd)
        finally:os.close(pfd)
    finally:
        if os.path.exists(name):os.unlink(name)


def install(prefix,profile_file,expected_current=None,expected_worker=None):
    if os.geteuid()!=0:raise PermissionError('Root required')
    prefix=Path(prefix)
    if not prefix.is_absolute() or '..' in prefix.parts or any(x not in '/._-abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789' for x in str(prefix)):
        raise ValueError('Canonical prefix required')
    p=validate(read_json(profile_file,private=True));m,data=sources()
    for key in ['ansible_config','inventory','known_hosts']:protected(p[key])
    protected(p['identity'],private=True)
    targets={n:prefix/path for n,path in DESTINATIONS.items()};config=prefix/'etc/daemon/host-liveness.json'
    data['entrypoint']=data['entrypoint'].replace(b'/usr/local/lib/daemon/host_liveness.py',str(targets['worker']).encode()).replace(b'/etc/daemon/host-liveness.json',str(config).encode())
    data['service']=data['service'].replace(b'/usr/local/lib/daemon/host_liveness.py',str(targets['worker']).encode()).replace(b'/etc/daemon/host-liveness.json',str(config).encode())
    changes={};metadata={}
    for name,path in targets.items():
        for parent in [path.parent,*path.parent.parents]:
            if parent.exists():protected(parent,directory=True)
            if parent==prefix:break
        if path.exists() or path.is_symlink():
            protected(path);st=path.stat();raw=path.read_bytes()
            if raw==data[name]:continue
            expected={'entrypoint':expected_current,'worker':expected_worker}.get(name)
            if not expected or hashlib.sha256(raw).hexdigest()!=expected:raise ValueError('Unknown existing runtime')
            metadata[name]={'mode':stat.S_IMODE(st.st_mode),'sha256':hashlib.sha256(raw).hexdigest()}
        else:metadata[name]={'absent':True}
        changes[name]=path
    if config.exists() or config.is_symlink():
        if read_json(config,private=True)!=p:raise ValueError('Existing profile differs')
    else:changes['profile']=config;metadata['profile']={'absent':True}
    for name in [p['state_dir'],str(Path(p['lock_file']).parent),str(Path(p['phoenix_state_file']).parent)]:
        path=Path(name)
        for parent in [path,*path.parents]:
            if parent.exists():protected(parent,directory=True)
    if not changes:return {'changed':False,'service_started':False,'timer_changed':False}
    checkpoint=prefix/'var/backups/daemon'/('host-liveness-'+str(time.time_ns()));checkpoint.mkdir(mode=0o700,parents=True)
    for name,path in changes.items():
        if path.exists():shutil.copy2(path,checkpoint/name);(checkpoint/name).chmod(0o600)
    (checkpoint/'metadata.json').write_text(json.dumps(metadata,indent=2));(checkpoint/'metadata.json').chmod(0o600)
    for path in [*[p.parent for p in targets.values()],config.parent,Path(p['state_dir']),Path(p['phoenix_state_file']).parent]:
        path.mkdir(mode=0o755,parents=True,exist_ok=True)
    Path(p['lock_file']).parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    for name in ['profile','worker','service','entrypoint']:
        if name not in changes:continue
        path=changes[name]
        if name=='profile':raw=(json.dumps(p,indent=2)+'\n').encode();mode=0o600
        else:raw=data[name];mode=int(m['runtime'][name]['mode'],8)
        write(path,raw,mode)
    return {'changed':True,'checkpoint':str(checkpoint),'runtime_files':len(targets),
            'profile_secret_values':False,'service_started':False,'timer_changed':False,
            'original_observation_or_findings_changed':False}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--prefix',default='/');p.add_argument('--profile',required=True);p.add_argument('--expected-current-sha256');p.add_argument('--expected-worker-sha256')
    a=p.parse_args();print(json.dumps(install(a.prefix,a.profile,a.expected_current_sha256,a.expected_worker_sha256)))
