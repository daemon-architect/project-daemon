#!/usr/bin/python3
"""Persist and enforce zero core-file limits on the issuing CA without restart."""
import json
import pathlib
import resource
import ssl
import subprocess
import time
import urllib.request

UNIT = 'step-ca.service'
DROPIN = pathlib.Path('/etc/systemd/system/step-ca.service.d/70-no-core-dump.conf')


def command(*args):
    return subprocess.check_output(args, text=True, stderr=subprocess.PIPE, timeout=15).strip()


def health():
    context = ssl.create_default_context(cafile='/etc/step-ca/certs/root_ca.crt')
    with urllib.request.urlopen('https://daemon-ca-issuing.daemon.home.arpa:9000/health', context=context, timeout=10) as response:
        assert response.status == 200 and json.load(response).get('status') == 'ok'


def main():
    assert not DROPIN.exists(), 'Existing policy requires review'
    assert not pathlib.Path('/proc/sys/kernel/core_pattern').read_text().lstrip().startswith('|'), 'Piped core handler requires separate review'
    cap = next(line.split()[1] for line in pathlib.Path('/proc/self/status').read_text().splitlines() if line.startswith('CapEff:'))
    assert int(cap, 16) & (1 << 24), 'CAP_SYS_RESOURCE required for rollback'
    assert command('systemctl', 'is-active', UNIT) == 'active'
    pid = int(command('systemctl', 'show', UNIT, '-p', 'MainPID', '--value'))
    assert pid > 1
    previous = resource.prlimit(pid, resource.RLIMIT_CORE)
    assert previous[0] == 0, 'Unexpected baseline; review before changing'
    health()
    checkpoint = pathlib.Path('/var/backups/daemon') / ('ca-core-limit-' + str(time.time_ns()))
    checkpoint.mkdir(parents=True, mode=0o700)
    (checkpoint / 'limits.json').write_text(json.dumps({'pid': pid, 'soft': previous[0], 'hard': previous[1]}))
    (checkpoint / 'limits.json').chmod(0o600)
    try:
        DROPIN.parent.mkdir(exist_ok=True)
        DROPIN.write_text('[Service]\n# Prevent key-bearing process memory from being saved as a core file.\nLimitCORE=0\n')
        DROPIN.chmod(0o644)
        command('systemctl', 'daemon-reload')
        assert command('systemctl', 'show', UNIT, '-p', 'LimitCORE', '--value') == '0'
        assert command('systemctl', 'show', UNIT, '-p', 'LimitCORESoft', '--value') == '0'
        resource.prlimit(pid, resource.RLIMIT_CORE, (0, 0))
        assert resource.prlimit(pid, resource.RLIMIT_CORE) == (0, 0)
        assert int(command('systemctl', 'show', UNIT, '-p', 'MainPID', '--value')) == pid
        health()
    except Exception:
        DROPIN.unlink(missing_ok=True)
        command('systemctl', 'daemon-reload')
        if int(command('systemctl', 'show', UNIT, '-p', 'MainPID', '--value')) == pid:
            resource.prlimit(pid, resource.RLIMIT_CORE, previous)
        raise
    print(json.dumps({'installed': True, 'persistent_soft_and_hard_limits_zero': True,
        'running_process_limits_zero': True, 'ca_tls_health_passed': True,
        'service_pid_unchanged': True, 'service_restarted': False, 'checkpoint': str(checkpoint)}))


if __name__ == '__main__':
    main()
