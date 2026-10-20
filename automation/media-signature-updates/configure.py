"""Configure existing vendor FreshClam daemon; never install packages or restart media apps."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time


def run(*args):
    return subprocess.check_output(args, text=True, stderr=subprocess.PIPE, timeout=30).strip()


def configure():
    config = Path('/etc/freshclam.conf')
    original = config.read_text()
    assert re.search(r'^\s*DatabaseMirror\s+database\.clamav\.net\s*$', original, re.M)
    service = 'clamav-freshclam.service'
    timer = 'clamav-freshclam-once.timer'
    assert run('systemctl', 'show', service, '-p', 'FragmentPath', '--value').startswith('/usr/lib/systemd/system/')
    timer_state = subprocess.run(['systemctl', 'is-enabled', timer], capture_output=True, text=True).stdout.strip()
    timer_active = subprocess.run(['systemctl', 'is-active', timer], capture_output=True, text=True).stdout.strip()
    assert timer_state == 'disabled' and timer_active == 'inactive', 'Review competing updater'
    before = {p: run('systemctl', 'show', service, '-p', p, '--value') for p in ['ActiveState', 'UnitFileState']}
    backup = Path('/var/backups/daemon/clamav-signatures') / str(time.time_ns())
    backup.mkdir(parents=True, mode=0o700)
    os.chmod(backup.parent, 0o700)
    shutil.copy2(config, backup / 'freshclam.conf')
    os.chmod(backup / 'freshclam.conf', 0o600)
    drop = Path('/etc/systemd/system/clamav-freshclam.service.d/daemon-recovery.conf')
    had_drop = drop.exists()
    if had_drop:
        shutil.copy2(drop, backup / 'daemon-recovery.conf')
    (backup / 'before.json').write_text(json.dumps({'service': before, 'dropin_existed': had_drop}))
    os.chmod(backup / 'before.json', 0o600)
    replacement = re.sub(r'^\s*Checks\s+\d+\s*$', 'Checks 12', original, flags=re.M)
    if not re.search(r'^Checks 12$', replacement, re.M):
        replacement += '\n# Check official signature updates every two hours.\nChecks 12\n'
    drop_text = '[Unit]\nStartLimitIntervalSec=0\n\n[Service]\nRestart=on-failure\nRestartSec=300\n'
    changed = replacement != original or not had_drop or drop.read_text() != drop_text
    if replacement != original:
        temp = config.with_name('freshclam.conf.daemon-stage')
        shutil.copy2(config, temp)
        temp.write_text(replacement)
        os.replace(temp, config)
        if shutil.which('restorecon'):
            subprocess.run(['restorecon', str(config)], check=True, capture_output=True)
    drop.parent.mkdir(parents=True, exist_ok=True)
    drop.write_text(drop_text)
    drop.chmod(0o644)
    run('systemctl', 'daemon-reload')
    run('systemctl', 'enable', service)
    if before['ActiveState'] == 'active' and changed:
        run('systemctl', 'restart', service)
    else:
        run('systemctl', 'start', service)
    assert run('systemctl', 'is-active', service) == 'active'
    assert run('systemctl', 'is-enabled', service) == 'enabled'
    assert run('systemctl', 'show', service, '-p', 'Restart', '--value') == 'on-failure'
    result = {'checked_at': time.time(), 'state': 'PASS', 'checks_per_day': 12,
              'daemon_active': True, 'enabled_at_boot': True,
              'restart_on_failure': True, 'retry_seconds': 300,
              'alternate_timer_disabled': True,
              'signature_version': run('clamscan', '--version'),
              'media_applications_restarted': False,
              'rollback_directory': str(backup),
              'config_sha256': hashlib.sha256(config.read_bytes()).hexdigest()}
    (backup / 'verification.json').write_text(json.dumps(result, indent=2))
    return result


if __name__ == '__main__':
    print(json.dumps(configure()))
