#!/usr/bin/python3
"""Run through a new SSH connection to accept a guarded MAC-only change."""
import json
import pathlib
import subprocess
import sys

checkpoint = pathlib.Path(sys.argv[1])
assert checkpoint.parent == pathlib.Path('/var/backups/daemon')
assert checkpoint.name.startswith('ssh-macs-') and checkpoint.name[9:].isdigit()
current = dict(line.split(' ', 1) for line in subprocess.check_output(
    ['/usr/sbin/sshd', '-T'], text=True).splitlines())
before = json.loads((checkpoint / 'before.json').read_text())
assert {k for k in set(current) | set(before) if current.get(k) != before.get(k)} == {'macs'}
assert current['macs'] == 'hmac-sha2-512-etm@openssh.com,hmac-sha2-256-etm@openssh.com,umac-128-etm@openssh.com'
(checkpoint / 'accepted').write_text('Fresh-session acceptance; effective access policy unchanged.\n')
(checkpoint / 'accepted').chmod(0o600)
unit = 'daemon-ssh-macs-rollback-' + checkpoint.name[9:]
loaded = subprocess.check_output(['systemctl', 'show', unit + '.timer', '-p', 'LoadState', '--value'], text=True).strip()
if loaded != 'not-found':
    subprocess.run(['systemctl', 'stop', unit + '.timer'], check=True, timeout=10)
print(json.dumps({'accepted': True, 'password_authentication_unchanged':
    current['passwordauthentication'] == before['passwordauthentication']}))
