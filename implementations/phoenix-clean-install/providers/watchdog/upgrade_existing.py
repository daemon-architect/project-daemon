#!/usr/bin/python3
"""Known-source migration; preserve budget, state, units and API recovery logic."""
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import stat
import time
from install import bundle,load_policy_module,protected

ROOT=Path('/')

def check_existing(manifest,targets):
    for name,p in targets.items():
        for directory in [p.parent,*p.parent.parents]:protected(directory)
        meta=p.lstat()
        unit=name not in ['supervisor','wrapper','policy']
        if not stat.S_ISREG(meta.st_mode) or meta.st_uid!=0 or meta.st_mode&0o002 or (meta.st_mode&0o020 and (not unit or meta.st_gid!=0)):raise ValueError('Unsafe deployed watchdog input')
    old={'supervisor':manifest['previous_supervisor_sha256'],'wrapper':manifest['previous_wrapper_sha256']}
    for name,p in targets.items():
        digest=hashlib.sha256(p.read_bytes()).hexdigest()
        if digest not in [manifest['runtime'][name]['sha256'],old.get(name)]:raise ValueError('Unknown deployed watchdog source')
    # Exact shared source is required; this upgrader does not migrate the guardian.
    if hashlib.sha256(targets['policy'].read_bytes()).hexdigest()!=manifest['runtime']['policy']['sha256']:raise ValueError('Shared policy differs')

def upgrade():
    if os.geteuid()!=0:raise PermissionError('Root migration required')
    manifest,sources=bundle();policy=load_policy_module()
    targets={name:ROOT/row['destination'] for name,row in manifest['runtime'].items()}
    check_existing(manifest,targets)
    private=ROOT/'var/lib/daemon/watchdog-supervision';private.mkdir(parents=True,exist_ok=True,mode=0o700)
    protected(private)
    if private.stat().st_mode&0o077:raise ValueError('Unsafe private watchdog history')
    fd=os.open(private/'lock',os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'a') as lock:
        meta=os.fstat(lock.fileno())
        if not stat.S_ISREG(meta.st_mode) or meta.st_uid!=0 or meta.st_mode&0o022:raise ValueError('Unsafe watchdog lock')
        os.fchmod(lock.fileno(),0o600)
        fcntl.flock(lock,fcntl.LOCK_EX)
        hist=private/'attempts.json';history=hist.read_bytes() if hist.exists() else None
        spec=importlib.util.spec_from_file_location('reviewed_watchdog',Path(__file__).parent/'watchdog_supervision.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
        mod.load_attempts(hist,time.time())
        profile=ROOT/'etc/daemon/watchdog-supervision.json'
        desired={'schema':'daemon.watchdog-supervision.v1','mode':'recover','input_state_dir':'/opt/daemon/state/phoenix'}
        if profile.exists() or profile.is_symlink():
            if mod.profile(profile)!=desired:raise ValueError('Existing profile differs; hold migration')
        if all(targets[n].read_bytes()==sources[n] for n in ['supervisor','wrapper']) and profile.exists():return {'state':'already_current','changed':False,'history_preserved':True}
        checkpoint=ROOT/'var/backups/daemon'/('watchdog-provider-'+str(time.time_ns()));checkpoint.mkdir(parents=True,mode=0o700)
        metadata={}
        for name in ['supervisor','wrapper']:
            p=targets[name];meta=p.stat();(checkpoint/name).write_bytes(p.read_bytes());metadata[name]={'mode':stat.S_IMODE(meta.st_mode),'uid':meta.st_uid,'gid':meta.st_gid,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
        metadata['profile_preexisted']=profile.exists();(checkpoint/'metadata.json').write_text(json.dumps(metadata,indent=2))
        if not profile.exists():policy.atomic_json(profile,desired,0o600)
        for name in ['supervisor','wrapper']:
            p=targets[name];meta=p.stat();policy.atomic_bytes(p,sources[name],stat.S_IMODE(meta.st_mode),meta.st_uid,meta.st_gid)
        if (hist.read_bytes() if hist.exists() else None)!=history:raise RuntimeError('Recovery history changed during migration')
        return {'state':'upgraded_without_restart','changed':True,'checkpoint':str(checkpoint),'history_preserved':True,'units_changed':False,'application_or_timer_restart':False,'sha256':{n:hashlib.sha256(targets[n].read_bytes()).hexdigest() for n in ['supervisor','wrapper']}}

if __name__=='__main__':print(json.dumps(upgrade()))
