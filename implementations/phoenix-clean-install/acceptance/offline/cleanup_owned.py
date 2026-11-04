#!/usr/bin/python3
"""Release one exact owned lease through its existing serialized systemd guard."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile
import time
ROOT=Path('/var/lib/daemon/phoenix-clean-acceptance')
GUARD_SHA256='687ae1e7acc0d377e14a9a68b39d3a26ec0174936c8bf038f7595031ccc8455c'

def check_identity(lease,config,run_id,commit,archive_sha):
    if not re.fullmatch(r'[0-9a-f]{32}',run_id) or not re.fullmatch(r'[0-9a-f]{40}',commit) or not re.fullmatch(r'[0-9a-f]{64}',archive_sha):raise ValueError('Explicit expected ownership required')
    if lease.get('run_id')!=run_id or lease.get('git_commit')!=commit or lease.get('git_archive_sha256')!=archive_sha or lease.get('vmid')!=9911:raise ValueError('Owned lease mismatch')
    if config is not None:
        if config.get('name')!='PHOENIX-CLEAN-VERIFY' or config.get('description')!='phoenix-clean-acceptance:'+run_id or int(config.get('onboot',0)) or any(k.startswith('net') for k in config):raise ValueError('Owned guest identity/isolation mismatch')
        for key,value in config.items():
            if re.fullmatch(r'(?:scsi|virtio|sata|ide|efidisk|tpmstate|unused)\d+',key):
                volume=value.split(',',1)[0]
                if 'media=cdrom' in value:
                    if volume not in ['none','local:iso/phoenix-clean-'+run_id+'.iso']:raise ValueError('Unowned ISO attachment')
                elif not volume.startswith('local-lvm:vm-9911-'):raise ValueError('Unowned guest volume')

def release(run_id,commit,archive_sha):
    if os.geteuid()!=0:raise PermissionError('Root owned cleanup required')
    p=ROOT/'lease.json';m=p.lstat()
    if not stat.S_ISREG(m.st_mode) or m.st_uid!=0 or m.st_mode&0o077:raise ValueError('Unsafe acceptance lease')
    lease=json.loads(p.read_text());check_identity(lease,None,run_id,commit,archive_sha)
    if lease.get('cleanup')=='temporary_vm_removed':return {'cleanup':'already_removed','seed_material_removed':lease.get('seed_material_removed')}
    guard=Path('/usr/local/sbin/daemon-phoenix-clean-guard')
    if hashlib.sha256(guard.read_bytes()).hexdigest()!=GUARD_SHA256:raise ValueError('Cleanup owner source differs')
    resources=json.loads(subprocess.check_output(['pvesh','get','/cluster/resources','--output-format','json'],text=True))
    config=json.loads(subprocess.check_output(['pvesh','get','/nodes/forge-01/qemu/9911/config','--output-format','json'],text=True)) if any(x.get('vmid')==9911 for x in resources) else None
    check_identity(lease,config,run_id,commit,archive_sha)
    lease['deadline']=time.time()-1
    fd,pending=tempfile.mkstemp(prefix='.lease-release-',dir=ROOT)
    try:
        with os.fdopen(fd,'w') as out:os.fchmod(out.fileno(),0o600);json.dump(lease,out);out.flush();os.fsync(out.fileno())
        os.replace(pending,p)
    finally:
        try:os.unlink(pending)
        except FileNotFoundError:pass
    # Timer and manual release share one oneshot owner; do not run two guard processes.
    subprocess.run(['systemctl','start','daemon-phoenix-clean-guard.service'],capture_output=True,check=True,timeout=240)
    after=json.loads(p.read_text());check_identity(after,None,run_id,commit,archive_sha)
    resources=json.loads(subprocess.check_output(['pvesh','get','/cluster/resources','--output-format','json'],text=True))
    if after.get('cleanup')!='temporary_vm_removed' or not after.get('seed_material_removed') or any(x.get('vmid')==9911 for x in resources):raise RuntimeError('Owned cleanup not verified')
    return {'cleanup':'temporary_vm_removed','seed_material_removed':True,'graceful_only':True,'vm_absent':True,'cleanup_timer_preserved':True}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run-id',required=True);p.add_argument('--commit',required=True);p.add_argument('--archive-sha256',required=True);a=p.parse_args();print(json.dumps(release(a.run_id,a.commit,a.archive_sha256)))
