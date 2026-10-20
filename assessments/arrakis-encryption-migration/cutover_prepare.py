"""Arrakis-local preparation only. Preserve private rollback state; do not stop services."""
import json, os, pathlib, sqlite3, subprocess, time
B = pathlib.Path('/var/lib/daemon/arrakis-local-encryption')
D = B / 'cutover'
os.umask(0o077)

def command(*args):
    p = subprocess.run(args, capture_output=True, text=True, timeout=60)
    if p.returncode:
        raise RuntimeError('Native preparation read failed')
    return p.stdout.strip()

def call(method, *args):
    from truenas_api_client import Client
    with Client(log_py_exceptions=False) as client:
        return client.call(method, *args)

def translated(path, rows):
    for row in sorted(rows, key=lambda x: len(x['source']), reverse=True):
        prefix = '/mnt/' + row['source']
        if path == prefix or path.startswith(prefix + '/'):
            return '/mnt/' + row['target'] + path[len(prefix):]
    return None

def prepare():
    assert not D.exists(), 'Existing cutover checkpoint requires review'
    plan = json.loads((B / 'catchup-plan.json').read_text())
    accepted = json.loads((B / 'acceptance-watcher.json').read_text())
    assert accepted['state'] == 'PASS_BOUNDED_ACCEPTANCE'
    assert accepted['snapshot'] == plan['snapshot']
    cfg = json.loads((B / 'config.json').read_text())
    assert command('zpool', 'list', '-H', '-o', 'health', cfg['pool']) == 'ONLINE'
    assert int(command('zfs', 'get', '-Hp', '-o', 'value', 'available', cfg['pool'])) > 2 * 1024**4
    shares = []
    for kind in ['nfs', 'smb']:
        for row in call('sharing.' + kind + '.query'):
            new = translated(row['path'], plan['datasets'])
            assert new is not None, 'Share outside migration scope'
            shares.append({'kind': kind, 'id': row['id'], 'old_path': row['path'], 'new_path': new, 'original': row})
    users = []
    for row in call('user.query', [], {'select': ['id', 'home']}):
        new = translated(row['home'], plan['datasets'])
        if new:
            users.append({'id': row['id'], 'old_path': row['home'], 'new_path': new})
    sources = []
    for row in plan['datasets']:
        props = dict(line.split('\t', 1) for line in command('zfs', 'get', '-Hp', '-o', 'property,value', 'readonly,canmount,mountpoint,mounted', row['source']).splitlines())
        assert props['readonly'] == 'off'
        assert command('zfs', 'get', '-Hp', '-o', 'value', 'readonly', row['target']) == 'on'
        sources.append({'source': row['source'], 'target': row['target'], 'properties': props})
    services = [x for x in call('service.query') if x['service'] in ['cifs', 'nfs']]
    assert len(services) == 2 and all(x['state'] == 'RUNNING' for x in services)
    snapshots = call('pool.snapshottask.query')
    jobs = call('core.get_jobs', [['state', 'in', ['RUNNING', 'WAITING']]])
    assert not jobs, 'Native jobs must be reviewed before maintenance'
    D.mkdir(mode=0o700)
    db = sqlite3.connect('file:/data/freenas-v1.db?mode=ro', uri=True)
    with sqlite3.connect(str(D / 'configuration.db')) as dst:
        db.backup(dst)
    db.close()
    (D / 'configuration.db').chmod(0o600)
    state = {'state': 'PREPARED_NOT_QUIESCED', 'created_at': time.time(), 'baseline': plan['snapshot'], 'shares': shares, 'users': users, 'sources': sources, 'services': services, 'snapshot_tasks': snapshots, 'production_paths_changed': False, 'writes_released': False}
    (D / 'private-checkpoint.json').write_text(json.dumps(state, indent=2))
    receipt = {'state': state['state'], 'observed_at': time.time(), 'shares': len(shares), 'user_homes': len(users), 'datasets': len(sources), 'configuration_checkpoint': True, 'production_paths_changed': False}
    (D / 'preparation.json').write_text(json.dumps(receipt, indent=2))
    return receipt

if __name__ == '__main__':
    try:
        print(json.dumps(prepare()))
    except Exception as e:
        print(json.dumps({'state': 'STOP_PREPARATION', 'error_type': type(e).__name__}))
        raise SystemExit(1)
