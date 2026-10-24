"""Retire only a reviewed oldest media kernel; preserve running and tested fallback.

No reboot, service restart, package download or persistent DNF policy change.
This uses the installed DNF API and its native RPM database lock.
"""
import argparse
import contextlib
import hashlib
import json
import logging
import os
from pathlib import Path
import subprocess
import time

OLD = '6.12.0-211.65.1.el10_2'
CURRENT = '6.12.0-211.67.1.el10_2.x86_64'
FALLBACK = '6.12.0-211.66.1.el10_2.x86_64'
NAMES = ('kernel-core', 'kernel-modules', 'kernel-modules-core', 'kernel-modules-extra')
UNITS = {'plex': ['plexmediaserver'], 'media': ['seerr', 'radarr', 'sonarr', 'prowlarr'],
         'download': ['daemon-sabnzbd', 'daemon-proton-guard', 'daemon-usenet-guard', 'daemon-sab-egress-lease']}


def run(*args):
    return subprocess.check_output(args, text=True, stderr=subprocess.PIPE, timeout=30).strip()


def expected_packages():
    return {name + '-' + OLD + '.x86_64' for name in NAMES}


def validate_plan(removals, installs, running, default):
    assert running == CURRENT and default == '/boot/vmlinuz-' + CURRENT
    assert not installs, 'No installations or upgrades permitted'
    assert set(removals) == expected_packages(), 'Unexpected removal transaction'
    assert all(CURRENT not in p and FALLBACK not in p for p in removals)


def files_digest():
    result = {}
    for version in (CURRENT, FALLBACK):
        for name in ('vmlinuz-' + version, 'initramfs-' + version + '.img'):
            p = Path('/boot') / name
            assert p.is_file() and p.stat().st_size > 1024 * 1024, 'Protected boot artifact missing'
            with p.open('rb') as stream:
                result[name] = hashlib.file_digest(stream, 'sha256').hexdigest()
        assert (Path('/usr/lib/modules') / version / 'modules.dep').is_file()
    return result


def packages():
    rows = run('rpm', '-qa', '--qf', '%{NAME}\t%{VERSION}-%{RELEASE}.%{ARCH}\n')
    return {name + '-' + version for row in rows.splitlines()
            for name, version in [row.split('\t')] if name in NAMES}


def active(unit):
    return subprocess.run(['systemctl', 'is-active', '--quiet', unit], capture_output=True).returncode == 0


def package_maintenance_pending(output):
    # list-jobs does not honor JSON output consistently on these systemd builds.
    # --plain --no-legend provides job ID, unit, type and state, or an empty list.
    units = []
    for line in output.splitlines():
        if not line.strip():
            continue
        parts = line.split()
        assert len(parts) >= 4 and parts[0].isdigit(), 'Unrecognized systemd job output'
        units.append(parts[1].lower())
    return any(any(word in unit for word in ['update', 'dnf', 'package']) for unit in units)


def apply(role, execute=False):
    import dnf
    assert os.geteuid() == 0 and role in UNITS
    running = run('uname', '-r')
    default = run('grubby', '--default-kernel')
    boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    before_packages = packages()
    for version in (CURRENT, FALLBACK):
        assert {n + '-' + version for n in NAMES}.issubset(before_packages)
    before_files = files_digest()
    required = UNITS[role] + ['sshd', 'auditd', 'wazuh-agent', 'rsyslog', 'kdump']
    assert all(active(unit) for unit in required), 'Required service not active'
    assert Path('/sys/kernel/kexec_crash_loaded').read_text().strip() == '1'
    assert not package_maintenance_pending(run('systemctl', 'list-jobs', '--plain', '--no-legend', '--no-pager')), 'Concurrent package maintenance'
    space = os.statvfs('/boot')
    before_free = space.f_bavail * space.f_frsize
    with dnf.Base() as base:
        base.conf.read()
        base.conf.clean_requirements_on_remove = False
        base.fill_sack(load_system_repo=True, load_available_repos=False)
        for package in sorted(expected_packages()):
            base.remove(package)
        base.resolve()
        removals = sorted(str(p) for p in base.transaction.remove_set)
        installs = sorted(str(p) for p in base.transaction.install_set)
        validate_plan(removals, installs, running, default)
        result = {'observed_at': time.time(), 'role': role, 'running_kernel': running,
                  'fallback_kernel': FALLBACK, 'removals': removals, 'installs': installs,
                  'executed': False}
        if not execute:
            return result
        checkpoint = Path('/var/lib/daemon/security-hardening') / ('old-kernel-' + str(time.time_ns()))
        checkpoint.mkdir(parents=True, mode=0o700)
        (checkpoint / 'before.json').write_text(json.dumps({**result, 'protected_boot_sha256': before_files}, indent=2))
        logging.basicConfig(filename=checkpoint / 'package-manager.log', level=logging.INFO)
        with (checkpoint / 'transaction.log').open('w') as stream, contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
            base.do_transaction()
        after_packages = packages()
        assert after_packages == before_packages - expected_packages()
        assert run('uname', '-r') == CURRENT and run('grubby', '--default-kernel') == default
        assert files_digest() == before_files, 'Running or fallback boot artifact changed'
        assert Path('/proc/sys/kernel/random/boot_id').read_text().strip() == boot
        assert all(active(unit) for unit in required)
        assert Path('/sys/kernel/kexec_crash_loaded').read_text().strip() == '1'
        space = os.statvfs('/boot')
        result.update(executed=True, checkpoint=str(checkpoint), completed_at=time.time(),
                      protected_boot_artifacts_unchanged=True, default_kernel_unchanged=True,
                      required_services_active=True, boot_identity_unchanged=True,
                      boot_bytes_reclaimed=space.f_bavail * space.f_frsize - before_free,
                      recovery='Running kernel and previously tested fallback retained; no rollback reboot performed')
        (checkpoint / 'result.json').write_text(json.dumps(result, indent=2))
        return result


if __name__ == '__main__':
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument('--role', choices=sorted(UNITS), required=True)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    print(json.dumps(apply(args.role, args.apply)))
