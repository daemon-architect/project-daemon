#!/usr/bin/python3
"""Collect secret-hidden native state into a new private local snapshot. Never reboot."""
import argparse
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import time

PATHS = {'resource': '/system resource', 'update': '/system package update',
         'routerboard': '/system routerboard', 'bridges': '/interface bridge',
         'ports': '/interface bridge port', 'vlans': '/interface bridge vlan',
         'bonds': '/interface bonding', 'interfaces': '/interface', 'logging': '/system logging'}


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--host', required=True, help='Authorized SSH user@management-host; no password')
    p.add_argument('--identity', required=True)
    p.add_argument('--known-hosts', required=True)
    p.add_argument('--output', required=True, help='New file in an existing protected local directory')
    a = p.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9._-]+@[A-Za-z0-9.:-]+', a.host):
        raise ValueError('Explicit authorized SSH target required')
    for name in (a.identity, a.known_hosts):
        st = Path(name).lstat()
        if not stat.S_ISREG(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o022:
            raise ValueError('Unsafe local SSH input')
    output = Path(a.output); st = output.parent.stat()
    if st.st_uid != os.getuid() or st.st_mode & 0o077:
        raise ValueError('Use a protected output directory')
    base = ['ssh', '-F', '/dev/null', '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes',
            '-o', 'IdentitiesOnly=yes', '-o', 'ConnectTimeout=10', '-o', 'UserKnownHostsFile='+a.known_hosts,
            '-i', a.identity, a.host]
    result = {'observed_at': time.time()}
    for key, path in PATHS.items():
        q = subprocess.run(base+[':put [:serialize to=json ['+path+' print as-value]]'],
                           capture_output=True, text=True, timeout=35)
        if q.returncode:
            print(json.dumps({'snapshot_written': False, 'native_read_failed': True}))
            return 2
        value = json.loads(q.stdout)
        result[key] = [value] if isinstance(value, dict) else value
        if not isinstance(result[key], list):
            raise ValueError('Unexpected native snapshot schema')
    fd = os.open(output, os.O_WRONLY|os.O_CREAT|os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w') as stream:
        json.dump(result, stream, indent=2); stream.flush(); os.fsync(stream.fileno())
    print(json.dumps({'snapshot_written': True, 'private': True}))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ValueError, OSError, subprocess.TimeoutExpired):
        print(json.dumps({'snapshot_written': False, 'read_incomplete': True}))
        raise SystemExit(2)
