"""Refresh the existing database before passive assessment; retain freshness gate."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time

UNIT = 'daemon-enterprise-vulnerability-monitor.service'
DATABASE = 'daemon-scanner-database.service'
PARENT = Path('/etc/systemd/system') / UNIT
DROPIN = Path('/etc/systemd/system') / (UNIT + '.d/database.conf')
CONTENT = '[Unit]\nWants=' + DATABASE + '\nAfter=' + DATABASE + '\n'


def apply(expected_parent_sha256):
    assert os.geteuid() == 0 and re.fullmatch(r'[a-f0-9]{64}', expected_parent_sha256)
    assert hashlib.sha256(PARENT.read_bytes()).hexdigest() == expected_parent_sha256
    assert not DROPIN.exists() and not DROPIN.is_symlink(), 'Existing override needs review'
    assert subprocess.run(['systemctl', 'is-active', '--quiet', UNIT], capture_output=True).returncode != 0
    checkpoint = Path('/var/lib/daemon/security-hardening') / ('assessment-order-' + str(time.time_ns()))
    checkpoint.mkdir(parents=True, mode=0o700)
    shutil.copy2(PARENT, checkpoint / UNIT)
    (checkpoint / UNIT).chmod(0o600)
    DROPIN.parent.mkdir(parents=True, exist_ok=True)
    try:
        DROPIN.write_text(CONTENT)
        DROPIN.chmod(0o644)
        subprocess.run(['systemctl', 'daemon-reload'], capture_output=True, check=True, timeout=30)
        subprocess.run(['systemd-analyze', 'verify', UNIT], capture_output=True, check=True, timeout=30)
        properties = subprocess.check_output(['systemctl', 'show', UNIT, '-p', 'Wants', '-p', 'After'], text=True)
        fields = dict(line.split('=', 1) for line in properties.splitlines())
        assert DATABASE in fields['Wants'].split() and DATABASE in fields['After'].split()
        assert hashlib.sha256(PARENT.read_bytes()).hexdigest() == expected_parent_sha256
    except Exception:
        DROPIN.unlink(missing_ok=True)
        subprocess.run(['systemctl', 'daemon-reload'], capture_output=True, timeout=30)
        raise
    result = {'observed_at': time.time(), 'database_refresh_requested_before_assessment': True,
              'parent_unit_unchanged': True, 'existing_freshness_gate_unchanged': True,
              'database_service_privileges_unchanged': True, 'checkpoint': str(checkpoint)}
    (checkpoint / 'result.json').write_text(json.dumps(result, indent=2))
    return result


if __name__ == '__main__':
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument('--parent-sha256', required=True)
    args = parser.parse_args()
    print(json.dumps(apply(args.parent_sha256)))
