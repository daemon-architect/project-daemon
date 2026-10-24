"""Remove only an unused inetutils-telnet client after a fresh root-owned preflight.

This never purges configuration, autoremoves dependencies, or changes services.
Rollback uses the recorded package version from the configured APT repository.
"""
import argparse
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import time


def run(args, check=True):
    return subprocess.run(args, capture_output=True, text=True, timeout=180, check=check)


def auth():
    output = run(['/usr/sbin/sshd', '-T']).stdout
    keys = {'passwordauthentication', 'pubkeyauthentication', 'permitrootlogin', 'usepam',
            'authenticationmethods', 'allowusers', 'allowgroups', 'denyusers', 'denygroups'}
    return {k: v for line in output.splitlines() if len(parts := line.split(None, 1)) == 2
            for k, v in [parts] if k in keys}


def apply(preflight_path):
    assert os.geteuid() == 0
    assert not preflight_path.is_symlink()
    st = preflight_path.stat()
    assert st.st_uid == 0 and not stat.S_IMODE(st.st_mode) & 0o077
    assert 0 <= time.time() - st.st_mtime < 180
    preflight = json.loads(preflight_path.read_text())
    assert preflight['installed_clients'] == ['inetutils-telnet']
    assert preflight['active_source_reference_count'] == 0 and preflight['source_files_checked'] > 0
    assert preflight['simulation_available'] and preflight['simulation_remove_packages'] == ['inetutils-telnet']
    assert not preflight['simulation_install_packages']
    for unit in ['apt-daily-upgrade.service', 'daemon-enterprise-security-update.service']:
        assert run(['systemctl', 'is-active', '--quiet', unit], check=False).returncode != 0
    plan = run(['apt-get', '-s', 'remove', 'inetutils-telnet']).stdout
    assert re.findall(r'^Remv ([^\s]+)', plan, re.M) == ['inetutils-telnet']
    assert not re.findall(r'^Inst ([^\s]+)', plan, re.M)
    version = run(['dpkg-query', '-W', '-f=${Version}', 'inetutils-telnet']).stdout.strip()
    before_auth = auth()
    services = ['ssh', 'auditd', 'wazuh-agent', 'rsyslog', 'cron', 'chrony', 'systemd-timesyncd']
    active = [u for u in services if run(['systemctl', 'is-active', '--quiet', u], check=False).returncode == 0]
    root = Path('/var/lib/daemon/security-hardening')
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    checkpoint = root / ('telnet-client-' + str(time.time_ns()))
    checkpoint.mkdir(mode=0o700)
    (checkpoint / 'before.json').write_text(json.dumps({'package': 'inetutils-telnet', 'version': version,
        'auth': before_auth, 'active_services': active, 'preflight': preflight}, indent=2))
    removal = run(['apt-get', '-y', '-o', 'DPkg::Lock::Timeout=15', '-o', 'APT::Get::AutomaticRemove=false',
                   'remove', 'inetutils-telnet'])
    assert re.findall(r'^Removing ([^\s]+)', removal.stdout, re.M) == ['inetutils-telnet']
    status = run(['dpkg-query', '-W', '-f=${db:Status-Abbrev}', 'inetutils-telnet'], check=False)
    assert not status.stdout.startswith('ii')
    run(['/usr/sbin/sshd', '-t'])
    assert auth() == before_auth
    assert all(run(['systemctl', 'is-active', '--quiet', u], check=False).returncode == 0 for u in active)
    result = {'checked_at': time.time(), 'removed_packages': ['inetutils-telnet'],
              'installed_version_before': version, 'authentication_preserved': True,
              'active_services_preserved': True, 'checkpoint': str(checkpoint),
              'rollback_requires_repository_access': True}
    (checkpoint / 'result.json').write_text(json.dumps(result, indent=2))
    print(json.dumps(result))


if __name__ == '__main__':
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument('--preflight-file', type=Path, required=True)
    args = parser.parse_args()
    apply(args.preflight_file)
