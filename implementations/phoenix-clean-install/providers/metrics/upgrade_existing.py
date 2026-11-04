#!/usr/bin/python3
"""Exact existing exporter migration; only that exporter is restarted."""
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import time
from exporter_config import load
from install import bundle,write_helper,directory
ROOT=Path('/')

def run(args):
    p=subprocess.run(args,capture_output=True,text=True,timeout=25)
    if p.returncode:raise RuntimeError('Metrics migration prerequisite failed')
    return p.stdout.strip()

def upgrade():
    if os.geteuid()!=0:raise PermissionError('Root migration required')
    m,sources=bundle();atomic=write_helper();targets={n:ROOT/r['destination'] for n,r in m['runtime'].items()}
    old={'exporter':m['previous_exporter_sha256'],'metrics':m['previous_metrics_sha256']};new_support={'config','90-reader-hardening.conf'}
    for name,p in targets.items():
        for q in [p.parent,*p.parent.parents]:directory(q)
        if name in new_support and not p.exists() and not p.is_symlink():continue
        st=p.lstat();unit='etc/systemd/system/' in m['runtime'][name]['destination']
        if not stat.S_ISREG(st.st_mode) or st.st_uid!=0 or st.st_mode&0o002 or (st.st_mode&0o020 and (not unit or st.st_gid!=0)):raise ValueError('Unsafe deployed metrics input')
        if hashlib.sha256(p.read_bytes()).hexdigest() not in [m['runtime'][name]['sha256'],old.get(name)]:raise ValueError('Unknown deployed metrics source')
    acl=ROOT/'etc/nftables.d/daemon-controller-metrics.nft';st=acl.lstat()
    if not stat.S_ISREG(st.st_mode) or st.st_uid!=0 or st.st_mode&0o022 or hashlib.sha256(acl.read_bytes()).hexdigest()!=m['previous_access_sha256']:raise ValueError('Unknown metrics access policy')
    assert run(['systemctl','is-active','daemon-controller-metrics-access.service'])=='active'
    run(['nft','list','table','inet','daemon_controller_metrics'])
    profile=ROOT/'etc/daemon/control-metrics.json';desired={'schema':'daemon.control-metrics.v1','bind_address':'0.0.0.0','port':9124,'state_dir':'/opt/daemon/state','max_json_bytes':1048576}
    if profile.exists() or profile.is_symlink():
        if load(profile)!=desired:raise ValueError('Existing metrics profile differs')
    if all(targets[n].exists() and targets[n].read_bytes()==sources[n] for n in ['exporter','metrics',*new_support]) and profile.exists():return {'state':'already_current','changed':False}
    checkpoint=ROOT/'var/backups/daemon'/('metrics-provider-'+str(time.time_ns()));checkpoint.mkdir(parents=True,mode=0o700);meta={'profile_preexisted':profile.exists(),'files':{}}
    for name in ['exporter','metrics',*new_support]:
        p=targets[name]
        if p.exists():
            st=p.stat();(checkpoint/name).write_bytes(p.read_bytes());meta['files'][name]={'mode':stat.S_IMODE(st.st_mode),'uid':st.st_uid,'gid':st.st_gid,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
        else:meta['files'][name]={'absent':True}
    (checkpoint/'metadata.json').write_text(json.dumps(meta,indent=2))
    if not profile.exists():atomic.atomic_json(profile,desired,0o600)
    for name in ['config','metrics','exporter','90-reader-hardening.conf']:
        p=targets[name];p.parent.mkdir(parents=True,exist_ok=True,mode=0o755);atomic.atomic_bytes(p,sources[name],int(m['runtime'][name]['mode'],8),0,0)
    run(['systemd-analyze','verify',str(targets['daemon-control-exporter.service'])]);run(['systemctl','daemon-reload']);run(['systemctl','restart','daemon-control-exporter.service'])
    assert run(['systemctl','is-active','daemon-control-exporter.service'])=='active'
    return {'state':'upgraded','changed':True,'checkpoint':str(checkpoint),'restarted_units':['daemon-control-exporter.service'],'network_policy_changed':False,'shared_sources_changed':False,'profile_mode':'existing_restricted_listener_preserved'}

if __name__=='__main__':print(json.dumps(upgrade()))
