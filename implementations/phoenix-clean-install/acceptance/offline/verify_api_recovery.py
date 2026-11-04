#!/usr/bin/python3
"""Destructive API failure checks ONLY in the owned, NIC-free expiry-guarded guest."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import ssl
import stat
import subprocess
import time
import urllib.request
import urllib.error

TABLE = 'daemon_api_proof'
API = 'phoenix-api.service'
TIMER = 'phoenix-watchdog.timer'
WATCH = 'phoenix-watchdog.service'


def command(args, timeout=20, check=True, **kw):
    return subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=check, **kw)


def identity(marker, run_id, commit, interfaces, hostname, now):
    if (marker.get('schema') != 'daemon.isolated-api-proof.v1'
            or marker.get('run_id') != run_id or marker.get('git_commit') != commit
            or marker.get('vmid') != 9911 or hostname != 'phoenix-clean-verify'
            or sorted(interfaces) != ['lo'] or type(marker.get('deadline')) not in (int, float)
            or not now + 180 < marker['deadline'] <= now + 5400
            or not re.fullmatch(r'[a-f0-9]{32}', run_id)
            or not re.fullmatch(r'[a-f0-9]{40}', commit)):
        raise ValueError('Owned isolated guest identity/deadline mismatch')


def show(unit, prop):
    return command(['systemctl', 'show', unit, '-p', prop, '--value']).stdout.strip()


def healthy(context):
    try:
        with urllib.request.urlopen('https://127.0.0.1:9400/api/v1/session', context=context, timeout=3) as r:
            data = json.loads(r.read(4096))
            return r.status == 200 and data.get('authenticated') is False and data.get('actions_enabled') is False
    except Exception:
        return False


def wait_health(context, before_pid, timeout=80):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if show(API, 'MainPID') not in ('0', before_pid) and healthy(context):
            return True
        time.sleep(2)
    return False


def timer_deadline_future():
    raw = show(TIMER, 'NextElapseUSecRealtime')
    if not raw or show(TIMER, 'ActiveState') != 'active':
        return False
    q = command(['date', '--date='+raw, '+%s'], check=False)
    return q.returncode == 0 and q.stdout.strip().isdigit() and int(q.stdout.strip()) > time.time()


def wait_timer_deadline(timeout=15):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if timer_deadline_future():
            return True
        time.sleep(.2)
    return False


def collect(run_id, commit):
    if os.geteuid() != 0:
        raise PermissionError('Isolated guest root required')
    marker_path = Path('/root/phoenix-isolation.json')
    meta = marker_path.lstat()
    if not stat.S_ISREG(meta.st_mode) or meta.st_uid != 0 or meta.st_mode & 0o077 or meta.st_size > 4096:
        raise ValueError('Unsafe candidate marker')
    marker = json.loads(marker_path.read_text())
    identity(marker, run_id, commit, [p.name for p in Path('/sys/class/net').iterdir()],
             Path('/etc/hostname').read_text().strip(), time.time())
    if Path('/root/source-git-commit').read_text().strip() != commit:
        raise ValueError('Source commit mismatch')
    if not Path('/root/phoenix-install-finished').exists():
        raise ValueError('Factory is not finished')
    for binary in ('nft', 'curl', 'systemctl'):
        if not shutil.which(binary):
            raise ValueError('Missing native prerequisite')
    if show(TIMER, 'UnitFileState') != 'disabled' or show(TIMER, 'ActiveState') != 'inactive':
        raise ValueError('Unexpected initial watchdog schedule')
    for p in ('/etc/daemon/watchdog-supervision.json', '/etc/daemon/coverage-freshness.json'):
        if json.loads(Path(p).read_text()).get('mode') != 'observe':
            raise ValueError('Candidate producer recovery must remain observe-only')
    ca = Path('/etc/daemon/pki/phoenix/root-ca.crt')
    context = ssl.create_default_context(cafile=str(ca))
    if not healthy(context):
        raise ValueError('Trusted candidate health unavailable')
    # Reconstruct the installed wrapper from the exact reviewed source and installer.
    import importlib.util
    source_dir = Path(__file__).resolve().parents[2]/'providers/watchdog'
    manifest = json.loads((source_dir/'SOURCE-MANIFEST.json').read_text())
    installer = source_dir/'install.py'
    if hashlib.sha256(installer.read_bytes()).hexdigest() != manifest['files']['install.py']:
        raise ValueError('Installer source mismatch')
    spec = importlib.util.spec_from_file_location('candidate_watchdog_install', installer)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    _, sources = mod.bundle()
    expected = mod.render_wrapper(sources['wrapper'], Path('/usr/local/lib/daemon/watchdog_supervision.py'), ca, 'tls')
    raw = Path('/usr/local/bin/phoenix-watchdog.sh').read_text()
    if raw.encode() != expected:
        raise ValueError('Installed watchdog does not match reviewed source')
    if ('URL="https://127.0.0.1:9400/api/v1/session"' not in raw
            or '--cacert "/etc/daemon/pki/phoenix/root-ca.crt"' not in raw
            or '--insecure' in raw):
        raise ValueError('Unknown watchdog transport')
    if command(['nft', 'list', 'table', 'inet', TABLE], check=False).returncode == 0:
        raise ValueError('Existing foreign proof table')
    result = {'observed_at': time.time(), 'isolated_identity_accepted': True,
              'source_commit': commit, 'network_interfaces': 0, 'onboot': False,
              'wrapper_sha256': hashlib.sha256(raw.encode()).hexdigest(),
              'verified_tls_health': True, 'production_operations': 0, 'verifier_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    # Preserve the existing trusted-local HTTP read boundary as diagnostic context only.
    q = command(['curl', '-fsS', '--connect-timeout', '2', '--max-time', '5',
                 '--output', '/dev/null', '--write-out', '%{http_code}',
                 'http://127.0.0.1:9400/api/v1/health'], check=False)
    result['legacy_loopback_http_liveness_supported'] = q.returncode == 0 and q.stdout == '200'
    try:
        with urllib.request.urlopen('https://127.0.0.1:9400/api/v1/health', context=context, timeout=3) as r:
            denied = r.status == 401
    except urllib.error.HTTPError as error:
        denied = error.code == 401
    result['detailed_https_health_requires_authentication'] = denied
    old_pid = show(API, 'MainPID')
    command(['systemctl', 'start', WATCH], timeout=30)
    result['healthy_api_not_restarted'] = show(API, 'MainPID') == old_pid and healthy(context)
    baseline_rules = json.loads(command(['nft', '-j', 'list', 'ruleset']).stdout)
    created_table = False
    try:
        command(['systemctl', 'enable', '--now', TIMER])
        old_pid = show(API, 'MainPID')
        started = time.monotonic()
        command(['systemctl', 'stop', API], timeout=30)
        result['timer_recovered_stopped_api'] = wait_health(context, old_pid)
        result['timer_recovery_seconds'] = round(time.monotonic() - started, 3)
        result['timer_has_future_deadline'] = wait_timer_deadline()
        command(['systemctl', 'disable', '--now', TIMER])
        if not result['timer_recovered_stopped_api']:
            raise ValueError('Natural watchdog timer did not recover API')
        # No NIC exists. Only the fixed loopback API flow is dropped; existing policy remains.
        command(['nft', 'add', 'table', 'inet', TABLE]); created_table = True
        rules = ('add chain inet '+TABLE+' output { type filter hook output priority -10; policy accept; }\n'
                 'add rule inet '+TABLE+' output ip daddr 127.0.0.1 tcp dport 9400 drop\n')
        command(['nft', '-f', '-'], input=rules)
        result['live_process_liveness_failure_observed'] = not healthy(context) and show(API, 'ActiveState') == 'active'
        old_pid = show(API, 'MainPID')
        command(['systemctl', 'start', WATCH], timeout=35)
        result['unresponsive_api_restarted'] = show(API, 'MainPID') not in ('0', old_pid)
    finally:
        command(['systemctl', 'disable', '--now', TIMER], check=False)
        if created_table:
            command(['nft', 'delete', 'table', 'inet', TABLE])
    result['owned_failure_rule_removed'] = command(['nft', 'list', 'table', 'inet', TABLE], check=False).returncode != 0
    result['final_verified_tls_health'] = healthy(context)
    result['watchdog_timer_restored_disabled'] = show(TIMER, 'UnitFileState') == 'disabled' and show(TIMER, 'ActiveState') == 'inactive'
    result['guardian_mode_still_observe'] = json.loads(Path('/etc/daemon/watchdog-supervision.json').read_text())['mode'] == 'observe'
    result['existing_metrics_policy_preserved'] = (json.loads(command(['nft', '-j', 'list', 'ruleset']).stdout) == baseline_rules and command(['nft', '--check', '-f', '/etc/nftables.d/daemon-controller-metrics.nft'], check=False).returncode == 0)
    result['accepted'] = all(result[k] is True for k in (
        'detailed_https_health_requires_authentication', 'healthy_api_not_restarted', 'timer_has_future_deadline',
        'timer_recovered_stopped_api', 'live_process_liveness_failure_observed',
        'unresponsive_api_restarted', 'owned_failure_rule_removed', 'final_verified_tls_health',
        'watchdog_timer_restored_disabled', 'guardian_mode_still_observe', 'existing_metrics_policy_preserved'))
    result['limits'] = ['Owned NIC-free candidate API only; no production failure injection.',
                       'This does not prove full upstream/receiver/MON/browser/whole-environment restore or seven-day autonomy.']
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--run-id', required=True)
    p.add_argument('--source-commit', required=True)
    p.add_argument('--confirm-isolated-failure-tests', required=True, action='store_true')
    a = p.parse_args()
    result = collect(a.run_id, a.source_commit)
    print(json.dumps(result, sort_keys=True))
    return 0 if result['accepted'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
