"""Briefly quiesce media job timers; never stop their running services.

Run as root on the media guest. Checkpoints stay local, including actual unit
names. A transient five-minute watchdog restores previously active timers if
the orchestration stops. Enabled timers resume normally after reboot.
"""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

WORDS = ('import', 'library-safety', 'reconcile', 'auto-update', 'verification')


def run(args, check=True):
    return subprocess.run(args, check=check, capture_output=True, text=True, timeout=30)


def selected(timer, triggers):
    return (re.fullmatch(r'[A-Za-z0-9_.@-]+\.timer', timer) is not None
            and any(t.endswith('.service') and any(w in t for w in WORDS)
                    for t in triggers)
            and not any(w in timer for w in ('egress', 'proton', 'security', 'guard')))


def restore(checkpoint):
    state = json.loads((checkpoint / 'state.json').read_text())
    assert checkpoint.is_absolute() and checkpoint.parent == Path('/var/lib/daemon/kernel-maintenance')
    current_boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    timers = state['timers']
    assert all(re.fullmatch(r'[A-Za-z0-9_.@-]+\.timer', t) for t in timers)
    if current_boot == state['boot_id']:
        for timer in timers:
            run(['systemctl', 'start', timer])
    result = {'restored': True, 'same_boot': current_boot == state['boot_id'], 'timer_count': len(timers)}
    (checkpoint / 'restore-result.json').write_text(json.dumps(result))
    print(json.dumps(result))


def arm():
    assert os.geteuid() == 0
    assert run(['/usr/local/sbin/daemon-update-permit'], check=False).returncode == 0
    assert run(['systemctl', 'is-active', '--quiet', 'daemon-enterprise-security-update.service'], check=False).returncode != 0
    rows = json.loads(run(['systemctl', 'list-units', '--all', '--type=timer', '--output=json']).stdout)
    timers = []
    for row in rows:
        timer = row['unit']
        triggers = run(['systemctl', 'show', timer, '-p', 'Triggers', '--value']).stdout.split()
        if row['active'] == 'active' and selected(timer, triggers):
            # Only enabled schedules are allowed: a reboot must restore them.
            assert run(['systemctl', 'is-enabled', timer], check=False).stdout.strip() == 'enabled'
            timers.append(timer)
    assert timers, 'No eligible enabled schedules; inspect before proceeding'
    root = Path('/var/lib/daemon/kernel-maintenance')
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    checkpoint = root / str(time.time_ns())
    checkpoint.mkdir(mode=0o700)
    boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    state = {'created_at': time.time(), 'boot_id': boot, 'timers': timers}
    (checkpoint / 'state.json').write_text(json.dumps(state))
    source = checkpoint / 'resume.py'
    source.write_text(Path(__file__).read_text())
    source.chmod(0o700)
    watch = 'daemon-kernel-schedule-resume-' + checkpoint.name
    run(['systemd-run', '--quiet', '--unit', watch, '--on-active=5m',
         '/usr/bin/python3', str(source), 'restore', str(checkpoint)])
    try:
        for timer in timers:
            run(['systemctl', 'stop', timer])
        assert all(run(['systemctl', 'is-active', '--quiet', t], check=False).returncode != 0 for t in timers)
    except Exception:
        restore(checkpoint)
        raise
    print(json.dumps({'armed': True, 'checkpoint': str(checkpoint), 'timer_count': len(timers),
                      'watchdog_seconds': 300, 'running_services_stopped': False,
                      'enabled_boot_schedules_preserved': True}))


if __name__ == '__main__':
    os.umask(0o077)
    if len(sys.argv) == 2 and sys.argv[1] == 'arm':
        arm()
    elif len(sys.argv) == 3 and sys.argv[1] == 'restore':
        restore(Path(sys.argv[2]))
    else:
        raise SystemExit('Use arm, or restore with the root-only checkpoint path')
