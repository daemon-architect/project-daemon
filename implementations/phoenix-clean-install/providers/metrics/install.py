#!/usr/bin/python3
"""Fresh bounded exporter placement. Nothing is enabled, started or applied."""
import argparse
import hashlib
import importlib.util
import ipaddress
import json
import os
from pathlib import Path
import re
import stat
from exporter_config import load
BASE=Path(__file__).resolve().parent

def bundle():
    m=json.loads((BASE/'SOURCE-MANIFEST.json').read_text());result={}
    expected={'exporter','config','metrics','bounded','registry','write_helper','daemon-control-exporter.service','05-metrics-access.conf','bounded-analytics.conf','90-reader-hardening.conf','daemon-controller-metrics-access.service'}
    if set(m['runtime'])!=expected:raise ValueError('Incomplete metrics source manifest')
    for name,row in m['runtime'].items():
        p=(BASE/row['source']).resolve()
        if not p.is_relative_to(BASE.parents[3]):raise ValueError('Source outside reviewed checkout')
        raw=p.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=row['sha256']:raise ValueError('Metrics source hash mismatch')
        result[name]=raw
    return m,result

def write_helper():
    m,_=bundle();p=BASE/m['runtime']['write_helper']['source'];spec=importlib.util.spec_from_file_location('reviewed_metrics_atomic',p);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod

def directory(path):
    if path.exists() or path.is_symlink():
        meta=path.lstat()
        if not stat.S_ISDIR(meta.st_mode) or meta.st_uid!=0 or meta.st_mode&0o022:raise ValueError('Unsafe metrics placement directory')

def monitor_address(value):
    ip=ipaddress.IPv4Address(value)
    nets=[ipaddress.IPv4Network(x) for x in ['10.0.0.0/8','172.16.0.0/12','192.168.0.0/16']]
    if not any(ip in n for n in nets):raise ValueError('Explicit private management monitor address required')
    return str(ip)

def install(prefix,profile_file,monitor):
    if os.geteuid()!=0:raise PermissionError('Root placement required')
    prefix=Path(prefix)
    if not prefix.is_absolute() or '..' in prefix.parts or not re.fullmatch(r'/[A-Za-z0-9_./-]*',str(prefix)):raise ValueError('Canonical prefix required')
    for p in [prefix,*prefix.parents]:directory(p)
    profile=load(Path(profile_file));monitor=monitor_address(monitor)
    if profile['bind_address']!='127.0.0.1':raise ValueError('Fresh exporter binds loopback until access is accepted')
    m,sources=bundle();paths={n:prefix/r['destination'] for n,r in m['runtime'].items()};config=prefix/'etc/daemon/control-metrics.json';acl=prefix/'etc/nftables.d/daemon-controller-metrics.nft'
    for name,p in paths.items():
        if p.exists() or p.is_symlink():
            st=p.lstat()
            if name not in ['bounded','registry','write_helper'] or not stat.S_ISREG(st.st_mode) or st.st_uid!=0 or st.st_mode&0o022 or p.read_bytes()!=sources[name]:raise FileExistsError('Existing exporter or mismatched shared dependency')
    if config.exists() or config.is_symlink() or acl.exists() or acl.is_symlink():raise FileExistsError('Existing exporter profile/access policy')
    for p in [*paths.values(),config,acl]:
        for parent in [p.parent,*p.parent.parents]:
            directory(parent)
            if parent==prefix:break
    for name,p in paths.items():
        if p.exists():continue
        p.parent.mkdir(parents=True,exist_ok=True,mode=0o755);raw=sources[name]
        if name=='daemon-control-exporter.service':raw=raw.replace(b'/opt/daemon/scripts/daemon-control-exporter.py',str(paths['exporter']).encode())
        fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,int(m['runtime'][name]['mode'],8))
        with os.fdopen(fd,'wb') as f:f.write(raw)
    for p in [config,acl]:p.parent.mkdir(parents=True,exist_ok=True,mode=0o755)
    fd=os.open(config,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'w') as f:json.dump(profile,f,indent=2);f.write('\n')
    body=(BASE/'access.nft.example').read_text().replace('<MONITOR_IPV4_ADDRESS>',monitor)
    fd=os.open(acl,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'w') as f:f.write(body)
    return {'state':'placed_not_started','loopback_only':True,'access_applied':False,'service_enabled':False,'history_or_state_copied':False,'runtime_files':len(paths)}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--prefix',default='/');p.add_argument('--profile',required=True);p.add_argument('--monitor-address',required=True);a=p.parse_args();print(json.dumps(install(a.prefix,a.profile,a.monitor_address)))
