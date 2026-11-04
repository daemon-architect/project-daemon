#!/usr/bin/python3
"""Exact known-source replacement of one fixed observer; starts/reloads nothing."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import stat
import subprocess
import tempfile
import time
import render
import native_acceptance

BEFORE='6471d6cd41c5a4cc667989e433d4840e286085328e0e16932aa1b2185305b620'
TARGET=Path('/usr/local/sbin/daemon-phoenix-observe.php')
BACKUPS=Path('/var/backups/daemon')


def classify(current,desired):
    if current==desired:return False
    if hashlib.sha256(current).hexdigest()!=BEFORE:raise ValueError('Unknown installed observer; stop')
    return True


def atomic(path,data,mode,uid,gid):
    fd,tmp=tempfile.mkstemp(prefix='.observer-bounds-',dir=path.parent)
    try:
        os.fchmod(fd,mode);os.fchown(fd,uid,gid)
        with os.fdopen(fd,'wb') as out:out.write(data);out.flush();os.fsync(out.fileno())
        os.replace(tmp,path)
        parent=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(parent)
        finally:os.close(parent)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)


def install(settings):
    if os.geteuid()!=0 or platform.system()!='FreeBSD':raise PermissionError('Native root FreeBSD installation required')
    desired=render.render(json.loads(render.protected_read(settings)))
    current=render.protected_read(TARGET)
    meta=TARGET.lstat()
    if stat.S_IMODE(meta.st_mode)!=0o700 or not TARGET.parent.is_dir():raise ValueError('Unexpected native receiver metadata')
    parent=TARGET.parent.lstat()
    if not stat.S_ISDIR(parent.st_mode) or parent.st_uid!=0 or parent.st_mode&0o022:raise ValueError('Unsafe native parent')
    if not classify(current,desired):return {'changed':False,'source_sha256':hashlib.sha256(desired).hexdigest(),'services_restarted':False}
    proof=native_acceptance.run()
    if not proof.get('accepted'):raise ValueError('Owned native cases failed; production unchanged')
    BACKUPS.mkdir(mode=0o700,parents=True,exist_ok=True);st=BACKUPS.lstat()
    if not stat.S_ISDIR(st.st_mode) or st.st_uid!=0 or st.st_mode&0o022:raise ValueError('Unsafe checkpoint parent')
    checkpoint=BACKUPS/('observer-bounds-'+str(time.time_ns()));checkpoint.mkdir(mode=0o700)
    candidate=checkpoint/'candidate.php';candidate.write_bytes(desired);candidate.chmod(0o600)
    q=subprocess.run(['/usr/local/bin/php','-l',str(candidate)],capture_output=True,text=True,timeout=10)
    if q.returncode:raise ValueError('Candidate syntax failed; production unchanged')
    original=checkpoint/'receiver-before.php';original.write_bytes(current);original.chmod(0o600)
    m=checkpoint/'metadata.json';m.write_text(json.dumps({'before_sha256':hashlib.sha256(current).hexdigest(),'after_sha256':hashlib.sha256(desired).hexdigest(),'mode':'0700','uid':meta.st_uid,'gid':meta.st_gid}));m.chmod(0o600)
    if render.protected_read(TARGET)!=current:raise ValueError('Native source changed concurrently; stop')
    atomic(TARGET,desired,0o700,meta.st_uid,meta.st_gid)
    if render.protected_read(TARGET)!=desired:raise RuntimeError('Post-placement verification failed; inspect checkpoint')
    return {'changed':True,'source_sha256':hashlib.sha256(desired).hexdigest(),'checkpoint':str(checkpoint),
            'native_cases_passed':True,'services_restarted':False,'network_or_authorization_changed':False,
            'timers_or_observation_history_changed':False}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--settings',required=True);a=p.parse_args()
    try:print(json.dumps(install(a.settings)))
    except (OSError,ValueError,PermissionError,RuntimeError,subprocess.SubprocessError):
        print(json.dumps({'accepted':False,'reason':'Source/platform/metadata/native acceptance or placement failed; inspect protected local checkpoint'}));raise SystemExit(1)
