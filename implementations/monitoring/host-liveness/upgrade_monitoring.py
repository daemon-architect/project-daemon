#!/usr/bin/python3
"""Register one data-only refresh; keep original budgets, profiles and timer."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import time
import shutil
from install import write
from host_liveness import protected,read_json

BASE=Path(__file__).resolve().parent
BEFORE={'guardian':['e7a5d632fc5a0b3ae78c0a3f18973f0f8e256f6c54afa9206916dd131b41996c','d6c3d9d144d5caa6bcc1809afb2c5646f1ec4b4db6ba7ff427f7b5c4d72c2e15'],
        'registry':['f84ec563c8c443afd38033853d451dd3e2256befbc7ade9b6f6fd176b9101bf4']}
PATHS={'guardian':'/usr/local/sbin/daemon-coverage-freshness','registry':'/usr/local/lib/daemon/monitoring_contracts.py'}


def bundle():
    manifest=json.loads((BASE/'SOURCE-MANIFEST.json').read_text())
    rows=manifest['monitoring'];sources={}
    if set(rows)!=set(PATHS):raise ValueError('Incomplete monitoring inputs')
    for name,row in rows.items():
        p=(BASE/row['source']).resolve()
        if not p.is_relative_to(BASE.parents[1]) or hashlib.sha256(p.read_bytes()).hexdigest()!=row['sha256']:
            raise ValueError('Monitoring source pin mismatch')
        compile(p.read_bytes(),name,'exec');sources[name]=p.read_bytes()
    return sources


def preflight(sources):
    for name,path in PATHS.items():
        p=protected(path)
        if hashlib.sha256(p.read_bytes()).hexdigest() not in BEFORE[name]+[hashlib.sha256(sources[name]).hexdigest()]:
            raise ValueError('Unknown deployed monitoring source')
    for path in ['/etc/daemon/coverage-freshness.json','/var/lib/daemon/coverage-freshness/attempts.json',
                 '/etc/daemon/control-metrics.json']:
        read_json(path,private=path.startswith('/etc'))
    health=read_json('/opt/daemon/state/phoenix/host-liveness-current.json')
    if (health.get('overall')!='healthy' or health.get('expected_host_count')!=8
            or not 0<=time.time()-health.get('observed_at',0)<120):
        raise ValueError('New host evidence must be healthy and current before registration')
    protected('/etc/systemd/system/daemon-host-liveness.service')
    return health


def upgrade(reload_metrics):
    if os.geteuid()!=0:raise PermissionError('Root migration required')
    sources=bundle();preflight(sources)
    targets={n:Path(p) for n,p in PATHS.items()}
    registry_changed=targets['registry'].read_bytes()!=sources['registry']
    changed=any(p.read_bytes()!=sources[n] for n,p in targets.items())
    budget=Path('/var/lib/daemon/coverage-freshness/attempts.json');before=read_json(budget)
    profile=Path('/etc/daemon/coverage-freshness.json');original_profile=profile.read_bytes()
    if not changed:return {'changed':False,'metrics_restarted':False}
    checkpoint=Path('/var/backups/daemon')/('host-liveness-monitoring-'+str(time.time_ns()));checkpoint.mkdir(mode=0o700)
    for name,p in targets.items():shutil.copy2(p,checkpoint/name);(checkpoint/name).chmod(0o600)
    (checkpoint/'profile-before.json').write_bytes(original_profile);(checkpoint/'profile-before.json').chmod(0o600)
    (checkpoint/'budget-before.json').write_text(json.dumps(before));(checkpoint/'budget-before.json').chmod(0o600)
    # Install narrow dispatch before making the new contract visible. All old
    # contracts and the existing parent timer retain their prior semantics.
    for name in ['guardian','registry']:
        path=targets[name];write(path,sources[name],stat.S_IMODE(path.stat().st_mode))
    restarted=False
    if reload_metrics and registry_changed:
        q=subprocess.run(['systemctl','restart','daemon-control-exporter.service'],capture_output=True,text=True,timeout=25)
        if q.returncode:raise RuntimeError('Exporter did not reload shared registry; checkpoint retained')
        restarted=True
    after=read_json(budget)
    if any(k not in after or any(x not in after[k] for x in rows if 0<=time.time()-x<86400) for k,rows in before.items()):
        raise RuntimeError('Existing budget history changed unexpectedly; inspect checkpoint')
    if profile.read_bytes()!=original_profile:raise RuntimeError('Guardian profile changed concurrently; inspect checkpoint')
    return {'changed':True,'checkpoint':str(checkpoint),'new_contracts':1,'total_contracts':22,
            'metrics_restarted':restarted,'application_restarted':False,'timer_changed':False,
            'existing_budget_entries_preserved':True,'profile_unchanged':True,
            'refresh_target':'daemon-host-liveness.service','broader_control_pipeline_started':False,
            'hashes':{n:hashlib.sha256(p.read_bytes()).hexdigest() for n,p in targets.items()}}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--reload-metrics',action='store_true');a=p.parse_args()
    print(json.dumps(upgrade(a.reload_metrics)))
