"""Explicit pinned transport for the existing fixed functional probe; no ambient SSH."""
import datetime
import hashlib
import ipaddress
import json
import math
import pathlib
import re
import shlex
import stat
import subprocess
import time

CONFIG = pathlib.Path('/etc/daemon/functional-transport.json')
PROBE = pathlib.Path('/usr/local/lib/daemon/functional_probe.py')
ROLES = {'media_ops': {'seerr', 'sonarr', 'radarr', 'prowlarr'}, 'plex': {'plex'}, 'download': {'sabnzbd'}}
FACTS = {'api_http', 'identity_http', 'authenticated_catalog_http', 'version', 'application_identity_verified', 'catalog_readable', 'queue_api_readable', 'queue_state'}


def private_address(value):
    address = ipaddress.ip_address(value)
    if address.version != 4 or not any(address in ipaddress.ip_network(net) for net in ['10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16']):
        raise ValueError('Private IPv4 management address required')
    return str(address)


def protected_file(path, maximum, private=False):
    path = pathlib.Path(path)
    metadata = path.lstat()
    if not stat.S_ISREG(metadata.st_mode) or metadata.st_uid != 0 or metadata.st_mode & (0o077 if private else 0o022) or not 0 < metadata.st_size <= maximum:
        raise ValueError('Unsafe protected transport input')
    parent = path.parent.lstat()
    if not stat.S_ISDIR(parent.st_mode) or parent.st_uid != 0 or parent.st_mode & 0o022:
        raise ValueError('Unsafe transport input directory')
    return path


def validate_config(data):
    if not isinstance(data, dict) or set(data) != {'schema', 'identity_file', 'known_hosts_file', 'targets'} or data['schema'] != 'daemon.phoenix.functional-transport.v1':
        raise ValueError('Unsupported functional transport configuration')
    for name in ['identity_file', 'known_hosts_file']:
        if not isinstance(data[name], str) or not pathlib.Path(data[name]).is_absolute() or any(c in data[name] for c in ['\r', '\n', '\x00']):
            raise ValueError('Invalid protected transport path')
    targets = data['targets']
    if not isinstance(targets, list) or len(targets) != 3:
        raise ValueError('Exactly three existing application roles required')
    names, roles, addresses = set(), set(), set()
    for target in targets:
        if not isinstance(target, dict) or set(target) != {'name', 'role', 'address'} or not re.fullmatch(r'[A-Z0-9][A-Z0-9-]{0,79}', target.get('name', '')) or target.get('role') not in ROLES:
            raise ValueError('Invalid functional target')
        address = private_address(target['address'])
        if target['name'] in names or target['role'] in roles or address in addresses:
            raise ValueError('Duplicate functional target identity')
        names.add(target['name']); roles.add(target['role']); addresses.add(address)
    if roles != set(ROLES):
        raise ValueError('Functional role coverage differs')
    return data


def load_config(path=None):
    data = validate_config(json.loads(protected_file(path or CONFIG, 16384, True).read_text()))
    protected_file(data['identity_file'], 32768, True)
    pins = protected_file(data['known_hosts_file'], 1024 * 1024)
    for target in data['targets']:
        result = subprocess.run(['ssh-keygen', '-F', target['address'], '-f', str(pins)], capture_output=True, timeout=5)
        if result.returncode != 0 or not result.stdout.strip():
            raise ValueError('Previously verified host pin missing')
    return data


def ssh_argv(config, target, source):
    # Only the reviewed local probe and one enumerated role become remote code.
    if target not in config['targets'] or target['role'] not in ROLES:
        raise ValueError('Target is not registered')
    compile(source, 'functional_probe.py', 'exec')
    code = "import json\nnamespace={'__name__':'functional_guest_probe'}\nexec(compile(" + repr(source) + ",'functional_probe.py','exec'),namespace)\nprint(json.dumps(namespace['main'](" + repr(target['role']) + ")))"
    return ['ssh', '-F', '/dev/null', '-T', '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes', '-o', 'GlobalKnownHostsFile=/dev/null', '-o', 'IdentitiesOnly=yes', '-o', 'IdentityAgent=none', '-o', 'ForwardAgent=no', '-o', 'ClearAllForwardings=yes', '-o', 'ConnectTimeout=5', '-o', 'UserKnownHostsFile=' + config['known_hosts_file'], '-i', config['identity_file'], 'root@' + private_address(target['address']), shlex.join(['python3', '-c', code])]


def bounded_result(value, role, now):
    if not isinstance(value, dict) or value.get('available') is not True:
        raise ValueError('Application observation unavailable')
    observed = value.get('observed_at')
    if type(observed) not in [int, float] or not math.isfinite(observed) or not 0 <= now - observed <= 120:
        raise ValueError('Invalid application observation clock')
    checks = value.get('checks')
    if not isinstance(checks, list) or len(checks) != len(ROLES[role]) or any(not isinstance(row, dict) for row in checks) or {row.get('id') for row in checks} != ROLES[role]:
        raise ValueError('Application cohort differs')
    rows = []
    for row in checks:
        if row.get('state') not in ['pass', 'fail', 'unavailable']:
            raise ValueError('Invalid application check result')
        name = {'seerr': 'Seerr API', 'sonarr': 'Sonarr authenticated API', 'radarr': 'Radarr authenticated API', 'prowlarr': 'Prowlarr authenticated API', 'plex': 'Plex identity and authenticated catalogue', 'sabnzbd': 'SABnzbd authenticated API'}[row['id']]
        result = {'id': row['id'], 'name': name, 'state': row['state'], 'detail': 'Read-only application response verified.' if row['state'] == 'pass' else 'Read-only application response failed or was unavailable.'}
        for name in ['duration_ms', 'http_status']:
            item = row.get(name)
            if type(item) is int and 0 <= item <= (999999 if name == 'duration_ms' else 599):
                result[name] = item
        facts = {}
        for name, item in (row.get('facts') or {}).items():
            if name not in FACTS:
                continue
            if name in ['application_identity_verified', 'catalog_readable', 'queue_api_readable']:
                if type(item) is not bool:
                    raise ValueError('Invalid application proof type')
                facts[name] = item
            elif name.endswith('_http'):
                if type(item) is not int or not 100 <= item <= 599:
                    raise ValueError('Invalid application HTTP proof')
                facts[name] = item
            elif name == 'version':
                if not isinstance(item, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._+~() -]{0,79}', item):
                    raise ValueError('Invalid application version')
                facts[name] = item
            elif name == 'queue_state':
                if item not in ['Downloading', 'Paused', 'Idle', 'Fetching', 'Checking', 'Repairing', 'Extracting', 'Moving', 'Running']:
                    raise ValueError('Unexpected queue state')
                facts[name] = item
        if row['state'] == 'pass':
            required = {'seerr': {'api_http': 200}, 'sonarr': {'api_http': 200, 'application_identity_verified': True}, 'radarr': {'api_http': 200, 'application_identity_verified': True}, 'prowlarr': {'api_http': 200, 'application_identity_verified': True}, 'plex': {'identity_http': 200, 'authenticated_catalog_http': 200, 'catalog_readable': True}, 'sabnzbd': {'api_http': 200, 'queue_api_readable': True}}[row['id']]
            if any(facts.get(key) != expected for key, expected in required.items()) or not facts.get('version') or row['id'] == 'sabnzbd' and 'queue_state' not in facts:
                raise ValueError('Incomplete application proof')
        if facts:
            result['facts'] = facts
        rows.append(result)
    return {'available': True, 'observed_at': observed, 'checks': rows, 'transport': 'explicit_pinned_ssh'}


def collect(target):
    config = load_config()
    peer = next(row for row in config['targets'] if row['name'] == target['name'] and row['role'] == target['role'])
    source = protected_file(PROBE, 128 * 1024).read_text()
    result = subprocess.run(ssh_argv(config, peer, source), capture_output=True, text=True, timeout=50)
    if result.returncode != 0 or len(result.stdout.encode()) > 128 * 1024:
        raise ValueError('Application RPC unavailable')
    return bounded_result(json.loads(result.stdout), target['role'], time.time())
