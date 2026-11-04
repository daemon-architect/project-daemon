#!/usr/bin/python3
"""Place the reviewed watchdog without enabling or starting it."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import stat

BASE=Path(__file__).resolve().parent

def protected(path):
    if path.exists() or path.is_symlink():
        meta=path.lstat()
        if not stat.S_ISDIR(meta.st_mode) or meta.st_uid!=0 or meta.st_mode&0o022:raise ValueError('Unsafe watchdog installation directory')

def bundle():
    manifest=json.loads((BASE/'SOURCE-MANIFEST.json').read_text())
    rows=manifest['runtime'];sources={}
    for name,row in rows.items():
        p=(BASE/row['source']).resolve()
        if not p.is_relative_to(BASE.parents[3]):raise ValueError('Source outside reviewed checkout')
        raw=p.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=row['sha256']:raise ValueError('Watchdog source hash mismatch')
        sources[name]=raw
    if set(rows)!={'supervisor','wrapper','policy','phoenix-watchdog.service','phoenix-watchdog.timer','80-guardian-supervision.conf','90-reliable-calendar.conf'}:raise ValueError('Incomplete watchdog runtime')
    return manifest,sources

def load_policy_module():
    bundle()
    spec=importlib.util.spec_from_file_location('reviewed_freshness_policy',BASE.parent/'freshness/freshness_policy.py')
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    import sys
    sys.modules['freshness_policy']=mod
    return mod

def render_wrapper(raw,supervisor,ca_file,api_transport):
    if api_transport not in ('tls','legacy-http'):raise ValueError('Unknown API transport')
    needle=b'URL="http://127.0.0.1:9400/api/v1/health"'
    curl=b'if ! curl -fsS '
    if raw.count(needle)!=1 or raw.count(curl)!=1:raise ValueError('Unknown wrapper template')
    raw=raw.replace(b'/usr/local/lib/daemon/watchdog_supervision.py',str(supervisor).encode())
    if api_transport=='tls':
        if not str(ca_file).startswith('/') or any(x in str(ca_file) for x in ['"','\n','\r','$','`']):raise ValueError('Unsafe local CA path')
        raw=raw.replace(needle,b'URL="https://127.0.0.1:9400/api/v1/session"')
        raw=raw.replace(curl,('if ! curl -fsS --cacert "'+str(ca_file)+'" ').encode())
    return raw

def install(prefix,profile_file,api_transport="tls"):
    if api_transport not in ('tls','legacy-http'):raise ValueError('Unknown API transport')
    if os.geteuid()!=0:raise PermissionError('Root installation required')
    prefix=Path(prefix)
    if not prefix.is_absolute() or '..' in prefix.parts or not re.fullmatch(r'/[A-Za-z0-9_./-]*',str(prefix)):raise ValueError('Use a canonical prefix')
    for path in [prefix,*prefix.parents]:protected(path)
    manifest,sources=bundle()
    spec=importlib.util.spec_from_file_location('candidate_watchdog',BASE/'watchdog_supervision.py')
    # Import only the exact pinned shared library; no production-path fallback.
    import sys
    sys.path.insert(0,str(BASE.parent/'freshness'))
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    settings=mod.profile(Path(profile_file))
    if settings['mode']!='observe':raise ValueError('Fresh watchdog must be observe-only')
    paths={name:prefix/row['destination'] for name,row in manifest['runtime'].items()}
    config=prefix/'etc/daemon/watchdog-supervision.json';private=prefix/'var/lib/daemon/watchdog-supervision';output=prefix/'opt/daemon/state/phoenix'
    if config.exists() or config.is_symlink() or (private/'attempts.json').exists() or (output/'watchdog-supervision-current.json').exists():raise FileExistsError('Existing watchdog configuration/evidence')
    for name,path in paths.items():
        if path.exists() or path.is_symlink():
            meta=path.lstat()
            if name!='policy' or not stat.S_ISREG(meta.st_mode) or meta.st_uid!=0 or meta.st_mode&0o022 or path.read_bytes()!=sources[name]:raise FileExistsError('Existing watchdog or mismatched shared dependency')
    for path in [*[p.parent for p in paths.values()],config.parent,private,output]:
        for p in [path,*path.parents]:
            protected(p)
            if p==prefix:break
    if private.exists() and private.stat().st_mode&0o077:raise ValueError('Watchdog history directory must be private')
    for p in paths.values():p.parent.mkdir(parents=True,exist_ok=True,mode=0o755)
    private.mkdir(parents=True,exist_ok=True,mode=0o700);output.mkdir(parents=True,exist_ok=True,mode=0o755);config.parent.mkdir(parents=True,exist_ok=True,mode=0o755)
    for name,path in paths.items():
        if path.exists():continue
        raw=sources[name]
        if name=='wrapper':raw=render_wrapper(raw,paths['supervisor'],prefix/'etc/daemon/pki/phoenix/root-ca.crt',api_transport)
        if name=='phoenix-watchdog.service':raw=raw.replace(b'/usr/local/bin/phoenix-watchdog.sh',str(paths['wrapper']).encode())
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,int(manifest['runtime'][name]['mode'],8))
        with os.fdopen(fd,'wb') as f:f.write(raw)
    fd=os.open(config,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'w') as f:json.dump(settings,f,indent=2);f.write('\n')
    return {'state':'installed_observe_only_not_started','service_or_timer_enabled':False,'recovery_history_seeded':False,'runtime_files':len(paths),'api_transport':api_transport,'tls_verification_required':api_transport=='tls'}

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--prefix',default='/');ap.add_argument('--profile',required=True);ap.add_argument('--api-transport',choices=['tls','legacy-http'],default='tls');args=ap.parse_args();print(json.dumps(install(args.prefix,args.profile,args.api_transport)))
