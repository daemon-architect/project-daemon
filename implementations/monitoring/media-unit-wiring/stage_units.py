#!/usr/bin/python3
"""Stage verified site-unit inputs into a new private directory; never install/control services."""
import argparse
import hashlib
import ipaddress
import json
import os
from pathlib import Path,PurePosixPath
import re
import shutil
import stat

BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[2]


def relative(value):
    if not isinstance(value,str) or not value or value.startswith('/') or '\\' in value or any(x in ['','..','.'] for x in value.split('/')):
        raise ValueError('Canonical relative path required')
    if not all(re.fullmatch(r'[A-Za-z0-9_.@-]+',x) for x in value.split('/')):raise ValueError('Invalid path component')
    return PurePosixPath(value)


def source(entry):
    rel=relative(entry['source'])
    if rel.parts[0] not in ['implementations','automation']:raise ValueError('Source outside reviewed tree')
    p=ROOT/rel
    for parent in [p,*p.parents]:
        if parent.is_symlink():raise ValueError('Source symlink refused')
        if parent==ROOT:break
    raw=p.read_bytes()
    if len(raw)>32768 or hashlib.sha256(raw).hexdigest()!=entry['source_sha256']:raise ValueError('Source bytes differ from bundle')
    return raw.decode()


def bindings(value,role,required):
    if not isinstance(value,dict) or set(value)!={'schema','roles'} or value['schema']!='daemon.media-unit-bindings.v1':raise ValueError('Invalid bindings schema')
    roles=value['roles']
    if not isinstance(roles,dict) or role not in roles or set(roles)-{'plex','media-ops','media-download'}:raise ValueError('Unknown bindings role')
    row=roles[role]
    if not isinstance(row,dict) or set(row)!=set(required):raise ValueError('Exact role bindings required')
    for key,raw in row.items():
        if not isinstance(raw,str):raise ValueError('Explicit IPv4 binding required')
        try:ip=ipaddress.IPv4Address(raw)
        except ipaddress.AddressValueError:raise ValueError('Invalid address binding') from None
        if str(ip)!=raw or ip.is_unspecified or ip.is_multicast or ip.is_loopback or ip.is_reserved:raise ValueError('Canonical unicast binding required')
    return row


def plan(bundle,role,profile):
    if not isinstance(bundle,dict) or bundle.get('schema')!='daemon.media-unit-wiring.v1' or role not in bundle.get('roles',{}):raise ValueError('Unknown bundle/role')
    rows=bundle['roles'][role]['units']
    if not isinstance(rows,list) or not 1<=len(rows)<=256:raise ValueError('Bounded role unit list required')
    required={key for row in rows for key in row['binding_keys']};values=bindings(profile,role,required);rendered=[];targets=set();vendor=0
    for row in rows:
        path=row['target']
        if not isinstance(path,str) or not path.startswith('/etc/systemd/system/'):raise ValueError('Unsupported native target')
        rel=relative(path.removeprefix('/etc/systemd/system/'))
        if path in targets:raise ValueError('Duplicate target')
        targets.add(path)
        text=source(row)
        if type(row['vendor_managed_reference_only']) is not bool:raise ValueError('Vendor classification required')
        if row['vendor_managed_reference_only']:vendor+=1;continue
        mode=int(row['mode'],8)
        if mode&0o022 or mode&~0o777:raise ValueError('Unsafe target mode')
        for key in row['binding_keys']:text=text.replace('@@'+key+'@@',values[key])
        if '@@' in text:raise ValueError('Unresolved unit binding')
        raw=text.encode();digest=hashlib.sha256(raw).hexdigest()
        rendered.append({'relative':'root/etc/systemd/system/'+str(rel),'data':raw,'mode':mode,
            'target':path,'source':row['source'],'rendered_sha256':digest,'matches_observed_native_bytes':digest==row['observed_native_sha256']})
    return rendered,vendor


def private_json(path):
    p=Path(path);st=p.lstat()
    if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.geteuid() or st.st_mode&0o077 or st.st_size>65536:raise ValueError('Private regular bindings file required')
    return json.loads(p.read_text())


def stage(bundle,role,profile,output):
    rows,vendor=plan(bundle,role,profile);p=Path(output)
    if not p.is_absolute() or p.exists() or p.is_symlink():raise ValueError('New absolute output required')
    st=p.parent.lstat()
    if not stat.S_ISDIR(st.st_mode) or st.st_uid!=os.geteuid() or st.st_mode&0o077:raise ValueError('Private owned parent required')
    p.mkdir(mode=0o700)
    try:
        for row in rows:
            target=p/row['relative'];target.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
            with target.open('xb') as stream:stream.write(row['data'])
            target.chmod(row['mode'])
        result={'schema':'daemon.media-unit-stage.v1','role':role,'site_files':len(rows),'vendor_references_not_staged':vendor,
                'source_reference':bundle['recorded_source_reference'],'production_changed':False,'service_actions_submitted':0,
                'files':[{k:v for k,v in row.items() if k not in ['data','mode']} for row in rows]}
        f=p/'deployment-plan.json';f.write_text(json.dumps(result,indent=2)+'\n');f.chmod(0o600)
    except BaseException:shutil.rmtree(p);raise
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--role',required=True,choices=['plex','media-ops','media-download']);parser.add_argument('--bindings',required=True);parser.add_argument('--output',required=True);args=parser.parse_args()
    try:
        result=stage(json.loads((BASE/'BUNDLE.json').read_text()),args.role,private_json(args.bindings),args.output)
        print(json.dumps({k:v for k,v in result.items() if k!='files'}))
    except (OSError,ValueError,KeyError,TypeError):
        print(json.dumps({'accepted':False,'reason':'Bundle/source/bindings/private-output verification failed','production_changed':False,'service_actions_submitted':0}));raise SystemExit(1)
