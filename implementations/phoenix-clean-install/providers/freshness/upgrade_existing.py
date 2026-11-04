#!/usr/bin/python3
"""Narrow known-source upgrade; existing budget, timer and application state stay."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import time
from install import bundle,DESTINATIONS
from freshness_policy import atomic_json,atomic_bytes,load_attempts,load_profile

BEFORE='bfc99608d451e4f84f029c2e87e55983ba46ce4a5bc3512e43b0a7b2265f9728'

def ensure_hardening(source):
    path=Path('/')/DESTINATIONS['hardening']
    if path.exists() or path.is_symlink():
        meta=path.lstat()
        if not stat.S_ISREG(meta.st_mode) or meta.st_uid!=0 or meta.st_mode&0o022 or path.read_text()!=source['hardening']:raise ValueError('Unknown guardian sandbox definition')
        return False
    path.parent.mkdir(parents=True,exist_ok=True,mode=0o755)
    meta=path.parent.lstat()
    if not stat.S_ISDIR(meta.st_mode) or meta.st_uid!=0 or meta.st_mode&0o022:raise ValueError('Unsafe guardian sandbox directory')
    atomic_bytes(path,source['hardening'].encode(),0o644)
    subprocess.run(['systemd-analyze','verify','daemon-coverage-freshness.service'],capture_output=True,check=True,timeout=20)
    subprocess.run(['systemctl','daemon-reload'],capture_output=True,check=True,timeout=20)
    return True

def upgrade():
    if os.geteuid()!=0:raise PermissionError('Root installation is required')
    source=bundle();worker=Path('/usr/local/sbin/daemon-coverage-freshness');policy=Path('/usr/local/lib/daemon/freshness_policy.py');config=Path('/etc/daemon/coverage-freshness.json')
    meta=worker.lstat()
    if not stat.S_ISREG(meta.st_mode) or meta.st_uid!=0 or meta.st_mode&0o022:raise ValueError('Unsafe guardian source')
    for name in ['registry','classifier','service','timer','completion','calendar']:
        path=Path('/')/DESTINATIONS[name];m=path.lstat()
        if not stat.S_ISREG(m.st_mode) or m.st_uid!=0 or m.st_mode&0o022 or path.read_text()!=source[name]:raise ValueError('Guardian dependency changed; stop and review')
    after=hashlib.sha256(source['guardian'].encode()).hexdigest();current=hashlib.sha256(worker.read_bytes()).hexdigest()
    if current==after:
        m=policy.lstat()
        if not stat.S_ISREG(m.st_mode) or m.st_uid!=0 or m.st_mode&0o022 or policy.read_text()!=source['policy']:raise ValueError('Installed guardian policy module changed')
        profile=load_profile(config);load_attempts(Path('/var/lib/daemon/coverage-freshness/attempts.json'),time.time())
        hardened=ensure_hardening(source)
        return {'state':'sandbox_installed_waiting_for_native_cycle' if hardened else 'already_installed','changed':hardened,'source_sha256':after,'mode':profile['mode'],'sandbox_installed':hardened,'application_restarted':False,'timer_restarted':False}
    if current!=BEFORE:raise ValueError('Unknown existing guardian; no replacement allowed')
    expected_profile={'schema':'daemon.freshness-guardian.v1','mode':'recover','input_state_dir':'/opt/daemon/state/phoenix'}
    # An interrupted installation can resume only with exactly these reviewed support files.
    if policy.exists() or policy.is_symlink():
        m=policy.lstat()
        if not stat.S_ISREG(m.st_mode) or m.st_uid!=0 or m.st_mode&0o022 or policy.read_text()!=source['policy']:raise ValueError('Unknown existing guardian policy module')
    if config.exists() or config.is_symlink():
        if load_profile(config)!=expected_profile:raise ValueError('Unknown existing guardian profile')
    load_attempts(Path('/var/lib/daemon/coverage-freshness/attempts.json'),time.time())
    active=subprocess.check_output(['systemctl','show','daemon-coverage-freshness.service','-p','ActiveState','--value'],text=True).strip()
    if active not in ['inactive','failed']:raise RuntimeError('Wait for the current guardian cycle; do not interrupt it')
    checkpoint=Path('/var/backups/daemon')/('freshness-provider-'+str(time.time_ns()));checkpoint.mkdir(mode=0o700);shutil.copy2(worker,checkpoint/'worker');(checkpoint/'worker').chmod(0o600)
    atomic_json(checkpoint/'metadata.json',{'mode':stat.S_IMODE(meta.st_mode),'uid':meta.st_uid,'gid':meta.st_gid,'before_sha256':BEFORE},0o600)
    for name in ['guardian','policy']:compile(source[name],name,'exec')
    # Write new support/config first. Old worker ignores them; new worker is last.
    atomic_bytes(policy,source['policy'].encode(),0o750)
    atomic_json(config,expected_profile,0o600)
    if hashlib.sha256(worker.read_bytes()).hexdigest()!=BEFORE:raise ValueError('Guardian changed during validation')
    atomic_bytes(worker,source['guardian'].encode(),stat.S_IMODE(meta.st_mode),meta.st_uid,meta.st_gid)
    ensure_hardening(source)
    return {'state':'installed_waiting_for_native_cycle','changed':True,'source_sha256':after,'checkpoint':str(checkpoint),
            'mode':'recover','history_rewritten':False,'timer_restarted':False,'application_restarted':False}

if __name__=='__main__':print(json.dumps(upgrade()))
