#!/usr/bin/python3
"""Render the recovered fixed observer; never print site bindings or deploy it."""
import argparse
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import stat
import uuid

BASE=Path(__file__).resolve().parent
SCHEMA='daemon.cerberus-observer-bindings.v1'
# Preserve the original native file's ending without new blank lines in Git.
NATIVE_TRAILING_NEWLINES=2
FIELDS={'schema','management_ipv4','tunnel_source_ipv4','tunnel_probe_ipv4','policy_rule_uuids','route_targets_ipv4'}


def address(value):
    if not isinstance(value,str):raise ValueError('Explicit IPv4 binding required')
    try:ip=ipaddress.IPv4Address(value)
    except ipaddress.AddressValueError:raise ValueError('Invalid IPv4 binding') from None
    if str(ip)!=value or ip.is_unspecified or ip.is_loopback or ip.is_multicast or ip.is_reserved:
        raise ValueError('Unicast canonical IPv4 binding required')
    return value


def validate(value):
    if not isinstance(value,dict) or set(value)!=FIELDS or value['schema']!=SCHEMA:
        raise ValueError('Invalid binding schema')
    for key in ['management_ipv4','tunnel_source_ipv4','tunnel_probe_ipv4']:address(value[key])
    rules=value['policy_rule_uuids'];targets=value['route_targets_ipv4']
    if not isinstance(rules,list) or len(rules)!=2 or any(not isinstance(x,str) for x in rules) or len(set(rules))!=2:
        raise ValueError('Exactly two distinct rule UUIDs required')
    for rule in rules:
        if not isinstance(rule,str):raise ValueError('Invalid rule UUID')
        try:canonical=str(uuid.UUID(rule))
        except (ValueError,AttributeError):raise ValueError('Invalid rule UUID') from None
        if canonical!=rule:raise ValueError('Canonical rule UUID required')
    if not isinstance(targets,list) or len(targets)!=7:raise ValueError('Exactly seven route targets required')
    for target in targets:address(target)
    if len(set(targets))!=7:raise ValueError('Distinct route targets required')
    return value


def protected_read(path,limit=65536):
    p=Path(path)
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as stream:
        before=os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_uid!=os.geteuid() or before.st_mode&0o077 or before.st_size>limit:
            raise ValueError('Unsafe private input')
        raw=stream.read(limit+1);after=os.fstat(stream.fileno())
    fields=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
    if len(raw)>limit or fields(before)!=fields(after) or fields(after)!=fields(p.lstat()):raise ValueError('Input changed or exceeded bound')
    return raw


def render(profile):
    value=validate(profile)
    m=json.loads((BASE/'SOURCE-MANIFEST.json').read_text())
    template=(BASE/'daemon-phoenix-observe.php.in').read_bytes()
    if hashlib.sha256(template).hexdigest()!=m['template_sha256']:raise ValueError('Template pin mismatch')
    substitutions={'MANAGEMENT_IPV4':value['management_ipv4'],'TUNNEL_SOURCE_IPV4':value['tunnel_source_ipv4'],
                   'TUNNEL_PROBE_IPV4':value['tunnel_probe_ipv4']}
    substitutions.update({'POLICY_RULE_UUID_'+str(i+1):v for i,v in enumerate(value['policy_rule_uuids'])})
    substitutions.update({'ROUTE_IPV4_'+str(i+1):v for i,v in enumerate(value['route_targets_ipv4'])})
    found=re.findall(rb'@@([A-Z0-9_]+)@@',template)
    if len(found)!=12 or {x.decode() for x in found}!=set(substitutions):raise ValueError('Incomplete fixed template')
    result=template
    for name,binding in substitutions.items():result=result.replace(('@@'+name+'@@').encode(),binding.encode())
    if b'@@' in result:raise ValueError('Unresolved template binding')
    return result.rstrip(b'\n')+b'\n'*NATIVE_TRAILING_NEWLINES


def write_new(path,raw):
    p=Path(path);s=p.parent.lstat()
    if not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.geteuid() or s.st_mode&0o077:raise ValueError('Private output directory required')
    fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    try:
        with os.fdopen(fd,'wb') as out:out.write(raw);out.flush();os.fsync(out.fileno())
    except BaseException:
        p.unlink(missing_ok=True);raise
    parent=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(parent)
    finally:os.close(parent)


def main():
    p=argparse.ArgumentParser();p.add_argument('--settings',required=True);choice=p.add_mutually_exclusive_group(required=True)
    choice.add_argument('--output');choice.add_argument('--check-against');p.add_argument('--expected-sha256');args=p.parse_args()
    try:
        raw=render(json.loads(protected_read(args.settings)))
        digest=hashlib.sha256(raw).hexdigest()
        if args.expected_sha256 and (not re.fullmatch('[0-9a-f]{64}',args.expected_sha256) or digest!=args.expected_sha256):raise ValueError('Rendered digest mismatch')
        if args.check_against:
            current=protected_read(args.check_against)
            if current!=raw:raise ValueError('Rendered observer differs from current source')
        else:write_new(args.output,raw)
        print(json.dumps({'rendered_sha256':digest,'matches_current':bool(args.check_against),'candidate_written':bool(args.output),'production_changed':False,'bindings_printed':False}))
        return 0
    except (OSError,ValueError,TypeError):
        print(json.dumps({'accepted':False,'reason':'Protected binding, template, output or source verification failed','production_changed':False,'bindings_printed':False}))
        return 1


if __name__=='__main__':raise SystemExit(main())
