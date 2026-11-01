#!/usr/bin/python3
"""Read-only acceptance of the fixed existing-controller recovery migration."""
import argparse
import datetime
import hashlib
import json
import os
import pathlib
import pwd
import ssl
import stat
import subprocess
import time
import urllib.request

TARGETS = {
    'infrastructure_inventory.py': '/opt/daemon/phoenix/api/infrastructure_inventory.py',
    'restore_projection.py': '/opt/daemon/phoenix/api/restore_projection.py',
    'server.py': '/opt/daemon/phoenix/api/server.py',
    'monitoring_contracts.py': '/usr/local/lib/daemon/monitoring_contracts.py',
    'coverage_freshness.py': '/usr/local/sbin/daemon-coverage-freshness',
}


def verify(bundle, not_before):
    assert os.geteuid() == 0
    assert set(bundle['files']) == set(TARGETS)
    assert type(not_before) in [int, float] and 0 < not_before < time.time()
    for name, target in TARGETS.items():
        item = bundle['files'][name]
        assert hashlib.sha256(item['source'].encode()).hexdigest() == item['sha256']
        path = pathlib.Path(target)
        metadata = path.lstat()
        assert stat.S_ISREG(metadata.st_mode) and metadata.st_uid == 0
        assert not metadata.st_mode & 0o022
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item['sha256']
    state = pathlib.Path('/var/lib/phoenix-inventory')
    root = pathlib.Path('/opt/daemon/state/phoenix')
    inventory = json.loads((state / 'current.json').read_text())
    recovery = json.loads((state / 'restore-assurance.json').read_text())
    inventory_at = datetime.datetime.fromisoformat(inventory['observed_at'].replace('Z', '+00:00')).timestamp()
    now = time.time()
    assert inventory_at > not_before and recovery['observed_at'] > not_before
    assert 0 <= now - inventory_at < 180 and 0 <= now - recovery['observed_at'] < 180
    assert inventory['status'] == 'current' and not inventory.get('error')
    assert recovery['producer'] == 'restricted_inventory_rpc'
    assert recovery['available'] is True and recovery['state'] == 'healthy'
    assert len(recovery['profiles']) == 4
    controller = next(row for row in recovery['profiles'] if row['id'] == 'ctrl')
    identity = controller['identity_recovery']
    assert controller['current'] is True and identity['state'] == 'verified'
    assert len(identity['checks']) == 7 and all(identity['checks'].values())
    uid = pwd.getpwnam('phoenix-inventory').pw_uid
    for legacy, name in [('inventory-current.json', 'current.json'), ('restore-assurance-current.json', 'restore-assurance.json')]:
        path = state / name
        metadata = path.lstat()
        assert stat.S_ISREG(metadata.st_mode) and metadata.st_uid == uid
        assert metadata.st_mode & 0o777 == 0o640
        assert subprocess.run(['runuser', '-u', 'phoenix-web', '--', 'test', '-r', str(path)], capture_output=True).returncode == 0
        link = root / legacy
        assert link.is_symlink() and link.lstat().st_uid == 0 and link.resolve() == path
    properties = dict(line.split('=', 1) for line in subprocess.check_output([
        'systemctl', 'show', 'phoenix-inventory.service', '-p', 'User', '-p', 'Result', '-p', 'ExecMainStatus'
    ], text=True).splitlines())
    assert properties['User'] == 'phoenix-inventory' and properties['Result'] == 'success' and properties['ExecMainStatus'] == '0'
    assert subprocess.run(['systemctl', 'is-enabled', 'daemon-restore-assurance-publisher.timer'], capture_output=True, text=True).stdout.strip() == 'disabled'
    assert subprocess.run(['systemctl', 'is-active', '--quiet', 'daemon-restore-assurance-publisher.service'], capture_output=True).returncode != 0
    guardian = json.loads((root / 'coverage-freshness-current.json').read_text())
    assert guardian['observed_at'] > not_before and 0 <= now - guardian['observed_at'] < 180
    rows = [row for row in guardian['checks'] if row['name'] in ['functional', 'restore_assurance', 'inventory']]
    assert len(rows) == 3 and all(row['state'] == 'healthy' for row in rows)
    restore_row = next(row for row in rows if row['name'] == 'restore_assurance')
    assert restore_row['unit'] == 'phoenix-inventory' and restore_row['max_age_seconds'] == 180
    functional = json.loads((root / 'functional-health-current.json').read_text())
    assert functional['state'] == 'healthy' and all(row['state'] == 'pass' for row in functional['checks'])
    context = ssl.create_default_context(cafile='/etc/daemon/pki/phoenix/root-ca.crt')
    with urllib.request.urlopen('https://phoenix.daemon.home.arpa:9400/api/v1/session', context=context, timeout=8) as response:
        assert response.status == 200 and type(json.loads(response.read(4096)).get('authenticated')) is bool
    probe = """import json,subprocess,sys
sys.path.insert(0,'/opt/daemon/phoenix/api');import inventory_transport as m
cfg=m.load_config();argv=m.ssh_argv(cfg)
q=subprocess.run(argv+['/usr/bin/id'],capture_output=True,text=True,timeout=55)
assert q.returncode==0;d=m.validate_payload(json.loads(q.stdout),cfg)
assert not q.stdout.startswith('uid=') and d['restore_assurance']['available']
forward=[x.replace('ClearAllForwardings=yes','ClearAllForwardings=no') for x in argv[:-1]]+['-W','127.0.0.1:22',argv[-1]]
q=subprocess.run(forward,input='',capture_output=True,text=True,timeout=15)
assert q.returncode!=0 and 'administratively prohibited' in q.stderr.lower()
print(json.dumps({'caller_command_replaced':True,'forwarding_denied':True,'contract':d['transport_contract']}))
"""
    query = subprocess.run(['runuser', '-u', 'phoenix-inventory', '--', 'python3', '-c', probe], capture_output=True, text=True, timeout=85)
    assert query.returncode == 0, 'Restricted RPC acceptance failed'
    authority = json.loads(query.stdout)
    return {
        'observed_at': time.time(), 'passed': True, 'later_automatic_cycle': True,
        'inventory_observed_at': inventory_at, 'recovery_observed_at': recovery['observed_at'],
        'current_profiles': 4, 'controller_identity_checks': 7, 'guest_count': len(inventory['guests']),
        'functional_checks': len(functional['checks']), 'functional_checks_passed': True,
        'trusted_session_https': 200, 'guardian_matches_producer': True,
        'retired_publisher_disabled': True, 'consumer_and_source_hashes_verified': True,
        'restricted_authority': authority, 'private_material_returned': False,
        'operations_triggered': False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', type=pathlib.Path, required=True)
    parser.add_argument('--not-before', type=float, required=True, help='Real cutover time; require a later naturally published observation.')
    args = parser.parse_args()
    metadata = args.bundle.lstat()
    assert stat.S_ISREG(metadata.st_mode) and metadata.st_uid == 0 and not metadata.st_mode & 0o077
    assert 0 < metadata.st_size < 8 * 1024 * 1024
    print(json.dumps(verify(json.loads(args.bundle.read_text()), args.not_before)))


if __name__ == '__main__':
    main()
