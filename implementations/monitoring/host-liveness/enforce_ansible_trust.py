#!/usr/bin/python3
"""Enable strict default trust; add a self alias only from an already pinned local host key."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import socket
import stat
import subprocess
import time
from host_liveness import protected
from install import write


def native(args):
    return subprocess.run(args,capture_output=True,text=True,timeout=15)


def peer_result(returncode,stderr):
    authenticated=0<=returncode<255
    verified=authenticated or (returncode==255 and 'Permission denied (' in stderr
        and 'Host key verification failed' not in stderr and 'IDENTIFICATION HAS CHANGED' not in stderr)
    return verified,authenticated


def rollback_alias(path,expected,before):
    if path.read_bytes()!=expected:raise RuntimeError('Trust file changed concurrently; preserve it for review')
    write(path,before,0o600)


def enforce(config,known_hosts,alias,address,identity,expected_config):
    if os.geteuid()!=0:raise PermissionError('Root required')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,127}',alias):raise ValueError('Explicit inventory alias required')
    config=protected(config);known_hosts=protected(known_hosts,private=True);identity=protected(identity,private=True)
    raw=config.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=expected_config:raise ValueError('Configuration changed; stop')
    addresses=json.loads(subprocess.check_output(['ip','-j','address','show'],text=True))
    local={x['local'] for row in addresses for x in row.get('addr_info',[]) if x.get('family') in ('inet','inet6')}
    resolved={x[4][0] for x in socket.getaddrinfo(alias,22)}
    if address not in local or not resolved or not resolved.issubset(local):
        raise ValueError('Alias is not this machine')
    lookup=native(['ssh-keygen','-F',address,'-f',str(known_hosts)])
    pins={tuple(line.split()[1:3]) for line in lookup.stdout.splitlines() if line and not line.startswith('#')}
    candidates=[]
    for p in Path('/etc/ssh').glob('ssh_host_*_key.pub'):
        if p.is_symlink():continue
        m=p.stat()
        if m.st_uid!=0 or m.st_mode&0o022:continue
        fields=p.read_text().split()
        if len(fields)>=2 and tuple(fields[:2]) in pins:candidates.append(tuple(fields[:2]))
    if not candidates:raise ValueError('No local public host key matches existing trusted address pin')
    key=next((x for x in candidates if x[0]=='ssh-ed25519'),candidates[0])
    existing=native(['ssh-keygen','-F',alias,'-f',str(known_hosts)])
    alias_pins={tuple(line.split()[1:3]) for line in existing.stdout.splitlines() if line and not line.startswith('#')}
    if alias_pins and key not in alias_pins:raise ValueError('Existing alias has a different pin; stop')
    text=raw.decode()
    updated,n=re.subn(r'(?im)^([ \t]*host_key_checking[ \t]*=[ \t]*)false[ \t]*$',r'\g<1>True',text)
    if n!=1:raise ValueError('Exactly one reviewed false default required')
    checkpoint=Path('/var/backups/daemon')/('ansible-strict-trust-'+str(time.time_ns()));checkpoint.mkdir(mode=0o700)
    for p in [config,known_hosts]:shutil.copy2(p,checkpoint/p.name);(checkpoint/p.name).chmod(0o600)
    old_hosts=known_hosts.read_bytes();added=not alias_pins
    expected_hosts=old_hosts.rstrip(b'\n')+b'\n'+(alias+' '+key[0]+' '+key[1]+'\n').encode() if added else old_hosts
    if added:write(known_hosts,expected_hosts,0o600)
    args=['ssh','-F','/dev/null','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','IdentitiesOnly=yes',
          '-o','UserKnownHostsFile='+str(known_hosts),'-o','ControlMaster=no','-o','ControlPath=none',
          '-o','ConnectTimeout=8','-i',str(identity),'root@'+alias,'/usr/bin/true']
    q=native(args)
    peer_verified,authentication_available=peer_result(q.returncode,q.stderr)
    if not peer_verified:
        if added:rollback_alias(known_hosts,expected_hosts,old_hosts)
        raise RuntimeError('Strict peer verification failed; alias pin rolled back')
    if known_hosts.read_bytes()!=expected_hosts:raise ValueError('Trust file changed concurrently; stop')
    if config.read_bytes()!=raw:raise ValueError('Configuration changed during verification; stop')
    write(config,updated.encode(),stat.S_IMODE(config.stat().st_mode))
    return {'strict_default_enabled':True,'verified_alias_pin_added':added,'native_self_host_identity_verified':True,'self_authentication_available':authentication_available,'probe_command_succeeded':q.returncode==0,
            'old_pins_preserved':True,'private_keys_copied':False,'authentication_changed':False,
            'checkpoint':str(checkpoint),'config_sha256':hashlib.sha256(config.read_bytes()).hexdigest()}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--config',required=True);p.add_argument('--known-hosts',required=True)
    p.add_argument('--self-alias',required=True);p.add_argument('--self-address',required=True)
    p.add_argument('--identity',required=True);p.add_argument('--expected-config-sha256',required=True);a=p.parse_args()
    print(json.dumps(enforce(a.config,a.known_hosts,a.self_alias,a.self_address,a.identity,a.expected_config_sha256)))
