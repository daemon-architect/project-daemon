#!/usr/bin/python3
"""Bounded registered-host liveness; secrets/raw diagnostics never enter receipts."""
import argparse
import datetime
import fcntl
import json
import math
import os
from pathlib import Path
import re
import signal
import socket
import stat
import subprocess
import tempfile
import time

SCHEMA = 'daemon.host-liveness.v1'
MAX_BYTES = 1024 * 1024


def protected(path, private=False, directory=False):
    p = Path(path); m = p.lstat()
    if (not (stat.S_ISDIR(m.st_mode) if directory else stat.S_ISREG(m.st_mode))
            or m.st_uid != 0 or m.st_mode & (0o077 if private else 0o022)):
        raise ValueError('Unsafe protected input')
    return p


def read_json(path, private=False):
    p = protected(path, private)
    fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as stream:
        m = os.fstat(stream.fileno())
        if not stat.S_ISREG(m.st_mode) or m.st_uid != 0 or m.st_mode & (0o077 if private else 0o022) or m.st_size > MAX_BYTES:
            raise ValueError('Input outside bound')
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES: raise ValueError('Input grew outside bound')
    return json.loads(raw)


def validate(p):
    required = {'schema','ansible_config','inventory','identity','known_hosts','expected_hosts',
                'local_host','local_hostname','native','state_dir','lock_file','phoenix_state_file'}
    if not isinstance(p, dict) or set(p) != required or p['schema'] != SCHEMA:
        raise ValueError('Invalid liveness profile')
    for key in ['ansible_config','inventory','identity','known_hosts','state_dir','lock_file','phoenix_state_file']:
        value = p[key]
        if not isinstance(value, str) or not re.fullmatch(r'/[A-Za-z0-9_./-]+',value) or '..' in Path(value).parts:
            raise ValueError('Explicit canonical paths required')
    hosts = p['expected_hosts']
    if not isinstance(hosts,list) or not 3 <= len(hosts) <= 64:
        raise ValueError('Invalid expected host cohort')
    if any(not isinstance(x,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,127}',x) for x in hosts):
        raise ValueError('Invalid registered hostname')
    if len(set(hosts)) != len(hosts):raise ValueError('Duplicate registered hostname')
    n = p['native']
    if not isinstance(n,dict) or set(n) != {'name','path','expected_name','max_age_seconds','required_checks'}:
        raise ValueError('Invalid native source contract')
    if n['name'] not in hosts or p['local_host'] not in hosts or n['name'] == p['local_host']:
        raise ValueError('Distinct registered native/local hosts required')
    if not isinstance(p['local_hostname'],str) or not re.fullmatch(r'[A-Za-z0-9._-]{1,253}',p['local_hostname']):
        raise ValueError('Explicit local hostname required')
    if not isinstance(n['expected_name'],str) or not n['expected_name']:
        raise ValueError('Explicit native identity required')
    if not isinstance(n['path'],str) or not re.fullmatch(r'/[A-Za-z0-9_./-]+',n['path']) or '..' in Path(n['path']).parts:
        raise ValueError('Explicit native state path required')
    if type(n['max_age_seconds']) is not int or not 30 <= n['max_age_seconds'] <= 300:
        raise ValueError('Invalid native freshness limit')
    if not isinstance(n['required_checks'],list) or not 1 <= len(n['required_checks']) <= 16:
        raise ValueError('Bounded native checks required')
    if any(not isinstance(x,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}',x) for x in n['required_checks']):
        raise ValueError('Invalid native check identity')
    if len(set(n['required_checks']))!=len(n['required_checks']):raise ValueError('Duplicate native check')
    return p


def failure_reason(value):
    text = json.dumps(value).lower()
    for needle,reason in [('remote host identification has changed','ssh_host_key_changed'),
                          ('host key verification failed','ssh_host_key_untrusted'),
                          ('permission denied','ssh_authentication_rejected'),
                          ('could not resolve','dns_resolution_failed'),
                          ('timed out','connection_timed_out'),
                          ('connection refused','connection_refused'),
                          ('setgroups','local_ssh_permission_failure'),
                          ('no such file or directory','probe_dependency_missing')]:
        if needle in text:return reason
    return 'remote_probe_failed'


def parse_ansible(raw, expected, rc):
    """An exact pong and complete unique expected cohort are required."""
    rows = {}; duplicates = set(); unexpected = False
    for line in raw.splitlines():
        m = re.match(r'^(\S+)\s+\|\s+(\S+).*?=>\s*(\{.*\})\s*$', line)
        if not m: continue
        name, status = m[1], m[2]
        if name not in expected: unexpected = True; continue
        if name in rows: duplicates.add(name)
        try: value = json.loads(m[3])
        except ValueError: value = {}
        ok = (status == 'SUCCESS' and isinstance(value,dict) and value.get('ping') == 'pong'
              and value.get('failed') is not True and value.get('unreachable') is not True)
        rows[name] = {'host':name,'status':'SUCCESS' if ok else 'FAILED','probe':'strict_ssh_python',
                      'reason':'native_pong' if ok else failure_reason(value)}
    for name in expected:
        if name not in rows or name in duplicates or unexpected:
            reason = ('duplicate_result' if name in duplicates else 'unexpected_result' if unexpected
                      else 'missing_result' if name not in rows else 'ansible_transaction_failed')
            rows[name] = {'host':name,'status':'FAILED','probe':'strict_ssh_python','reason':reason}
    if rc and all(row['status']=='SUCCESS' for row in rows.values()):
        rows={name:{'host':name,'status':'FAILED','probe':'strict_ssh_python','reason':'ansible_transaction_failed'} for name in expected}
    return rows


def native_result(data, contract, now):
    row = {'host':contract['name'],'status':'FAILED','probe':'restricted_native_observer'}
    if not isinstance(data,dict) or data.get('available') is not True:
        return {**row,'reason':'native_source_unavailable'}
    stamp = data.get('observed_at')
    try: fresh = type(stamp) in (int,float) and math.isfinite(stamp) and 0 <= now-stamp <= contract['max_age_seconds']
    except (OverflowError,TypeError): fresh = False
    if not fresh: return {**row,'reason':'native_source_stale_or_invalid'}
    if str(data.get('name','')).casefold() != contract['expected_name'].casefold():
        return {**row,'reason':'native_identity_mismatch'}
    monit = data.get('monit',{})
    if not isinstance(monit,dict) or monit.get('available') is not True or not isinstance(monit.get('summary'),str):
        return {**row,'reason':'native_monit_unavailable'}
    found = {}
    for line in monit['summary'].splitlines():
        bits = line.split()
        if bits and bits[0] in contract['required_checks']:
            if bits[0] in found: return {**row,'reason':'duplicate_native_check'}
            found[bits[0]] = len(bits) >= 3 and bits[1] == 'OK'
    if set(found) != set(contract['required_checks']):
        return {**row,'reason':'required_native_check_missing'}
    if not all(found.values()): return {**row,'reason':'native_core_check_failed'}
    return {**row,'status':'SUCCESS','reason':'fresh_native_core_checks',
            'source_age_seconds':round(now-stamp,3),'native_checks_passed':len(found)}


def execute(args, env, timeout):
    """Bound output and kill only this command's process group on deadline/overflow."""
    import selectors
    child = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, start_new_session=True)
    output = bytearray(); selector = selectors.DefaultSelector(); selector.register(child.stdout,selectors.EVENT_READ)
    deadline = time.monotonic()+timeout; stopped = False
    try:
        while selector.get_map():
            if time.monotonic() >= deadline: stopped=True; break
            for key,_ in selector.select(min(.2,max(0,deadline-time.monotonic()))):
                part = os.read(key.fd,65536)
                if not part: selector.unregister(key.fileobj); continue
                output.extend(part)
                if len(output)>MAX_BYTES: stopped=True; break
            if stopped: break
        if stopped:
            os.killpg(child.pid,signal.SIGTERM)
            try: child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                os.killpg(child.pid,signal.SIGKILL);child.wait(timeout=3)
            return 124,''
        return child.wait(timeout=3),output.decode(errors='replace')
    finally:
        selector.close();child.stdout.close()
        if child.poll() is None:
            try:os.killpg(child.pid,signal.SIGTERM)
            except ProcessLookupError:pass
            try:child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                try:os.killpg(child.pid,signal.SIGKILL)
                except ProcessLookupError:pass
                child.wait(timeout=3)


def atomic(path, value):
    path = Path(path); parent = protected(path.parent,directory=True)
    if path.exists() or path.is_symlink():
        protected(path); meta=path.stat(); mode=stat.S_IMODE(meta.st_mode);uid,gid=meta.st_uid,meta.st_gid
    else:mode,uid,gid=0o644,0,0
    fd,name=tempfile.mkstemp(prefix='.host-liveness-',dir=parent)
    try:
        os.fchmod(fd,mode);os.fchown(fd,uid,gid)
        with os.fdopen(fd,'w') as stream:
            json.dump(value,stream,indent=2);stream.write('\n');stream.flush();os.fsync(stream.fileno())
        os.replace(name,path)
        pfd=os.open(parent,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(pfd)
        finally:os.close(pfd)
    finally:
        if os.path.exists(name):os.unlink(name)


def collect(p):
    for key in ['ansible_config','inventory','known_hosts']:protected(p[key])
    protected(p['identity'],private=True)
    env={**os.environ,'ANSIBLE_CONFIG':p['ansible_config'],'ANSIBLE_HOST_KEY_CHECKING':'True',
         'ANSIBLE_PRIVATE_KEY_FILE':p['identity'],'ANSIBLE_NOCOLOR':'1',
         'ANSIBLE_LOCAL_TEMP':str(Path(p['lock_file']).parent/'ansible-tmp'),
         'ANSIBLE_SSH_ARGS':'-F /dev/null -o BatchMode=yes -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes'
          +' -o UserKnownHostsFile='+p['known_hosts']+' -o ControlMaster=no -o ControlPath=none -o ConnectTimeout=8'}
    expected=set(p['expected_hosts']); rows={}
    rc,raw=execute(['ansible-inventory','--list'],env,25)
    try:
        inventory=json.loads(raw);hostvars=inventory['_meta']['hostvars']
        if not isinstance(hostvars,dict):raise ValueError('Invalid inventory hostvars')
        found=set(hostvars)
    except (ValueError,KeyError,TypeError):found=set()
    if rc or found!=expected:
        return [{'host':h,'status':'FAILED','probe':'inventory_contract','reason':'expected_inventory_mismatch'} for h in sorted(expected)],rc or 2
    remotes=expected-{p['local_host'],p['native']['name']}
    rc,raw=execute(['ansible','all','--limit','all:!'+p['local_host']+':!'+p['native']['name'],
                    '-c','ssh','-m','ping','--forks',str(min(10,len(remotes))),'-o'],env,60)
    rows.update(parse_ansible(raw,remotes,rc))
    local=socket.gethostname()==p['local_hostname']
    rows[p['local_host']]={'host':p['local_host'],'status':'SUCCESS' if local else 'FAILED','probe':'local_python',
                          'reason':'expected_local_runtime' if local else 'local_identity_mismatch'}
    try:native=read_json(p['native']['path'])
    except (OSError,ValueError,UnicodeError):native={}
    rows[p['native']['name']]=native_result(native,p['native'],time.time())
    return [rows[h] for h in sorted(expected)],rc


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--profile',required=True);a=parser.parse_args()
    p=validate(read_json(a.profile,private=True));protected(p['state_dir'],directory=True)
    lock=Path(p['lock_file']);protected(lock.parent,directory=True)
    fd=os.open(lock,os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600);meta=os.fstat(fd)
    if not stat.S_ISREG(meta.st_mode) or meta.st_uid!=0 or meta.st_mode&0o077:raise ValueError('Unsafe lock')
    with os.fdopen(fd,'a') as stream:
        try:fcntl.flock(stream,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:print(json.dumps({'skipped':'another_check_running'}));return 0
        try:rows,rc=collect(p)
        except (OSError,ValueError,subprocess.SubprocessError):
            rows=[{'host':h,'status':'FAILED','probe':'collector','reason':'collector_dependency_failed'} for h in sorted(p['expected_hosts'])];rc=2
        healthy=[r['host'] for r in rows if r['status']=='SUCCESS'];bad=[r for r in rows if r['status']!='SUCCESS']
        now=datetime.datetime.now(datetime.timezone.utc);state={'project':'daemon','generated_at':now.strftime('%Y-%m-%dT%H:%M:%SZ'),
          'observed_at':time.time(),'available':True,'state':'healthy' if not bad and rc==0 else 'attention',
          'check':'registered_host_liveness','ansible_rc':rc,'healthy_count':len(healthy),'unhealthy_count':len(bad),
          'healthy':healthy,'unhealthy':bad,'overall':'healthy' if not bad and rc==0 else 'degraded',
          'expected_host_count':len(p['expected_hosts']),'results':rows,
          'scope':'Existing registered reachability cohort; application/security and other Enterprise assets have independent coverage.',
          'policy':{'strict_host_key_checking':True,'connection_reuse':False,'native_source_max_age_seconds':p['native']['max_age_seconds'],
                    'appliance_authentication_changed':False,'raw_diagnostics_retained':False}}
        base=Path(p['state_dir']);atomic(base/('health-'+now.strftime('%Y%m%dT%H%M%SZ')+'.json'),state);atomic(base/'health-current.json',state);atomic(Path(p['phoenix_state_file']),state)
        print(json.dumps({'healthy':len(healthy),'unhealthy':len(bad),'overall':state['overall'],'expected':len(rows)}))
    # Existing callers must keep running their event/decision stages after a degraded snapshot.
    return 0


if __name__=='__main__':
    raise SystemExit(main())
