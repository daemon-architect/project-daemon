"""Strict local inventory and explicit pinned SSH; no key contents are read."""
import ipaddress
from pathlib import Path
import re
import stat

UNIT = re.compile(r'[A-Za-z0-9_.:@-]{1,200}\.(?:timer|service)\Z')
NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,63}\Z')
FIELDS = {'name', 'address', 'guest_id', 'forced_probe', 'identity_file', 'known_hosts',
          'timers', 'services', 'timer_exceptions'}

def protected_file(value, private=False):
    path = Path(value)
    if not path.is_absolute() or '..' in path.parts:
        raise ValueError('Credential paths must be explicit absolute paths')
    meta = path.lstat()
    if not stat.S_ISREG(meta.st_mode) or meta.st_uid != 0 or meta.st_mode & (0o077 if private else 0o022):
        raise ValueError('Unsafe credential file metadata')
    return path

def validate_targets(value, verify_files=False):
    if not isinstance(value, list) or not 1 <= len(value) <= 64:
        raise ValueError('A bounded nonempty target inventory is required')
    names = set()
    for target in value:
        if not isinstance(target, dict) or set(target) - FIELDS:
            raise ValueError('Unknown target structure')
        name = target.get('name')
        if not isinstance(name, str) or not NAME.fullmatch(name) or name in names:
            raise ValueError('Invalid or duplicate target name')
        names.add(name)
        address = target.get('address')
        if address not in (None, ''):
            if not isinstance(address, str):
                raise ValueError('Remote address must be a private IP literal')
            try:
                address_value = ipaddress.ip_address(address)
            except ValueError:
                raise ValueError('Remote address must be a private IP literal') from None
            if not address_value.is_private or address_value.is_loopback or address_value.is_multicast or address_value.is_link_local or address_value.is_unspecified:
                raise ValueError('Remote address must be a private unicast IP')
            for field in ['identity_file', 'known_hosts']:
                path = target.get(field)
                if not isinstance(path, str) or not path.startswith('/') or '..' in Path(path).parts:
                    raise ValueError('Every SSH target needs explicit identity and host-key files')
                if verify_files:
                    protected_file(path, private=field == 'identity_file')
        elif any(field in target for field in ['identity_file', 'known_hosts']):
            raise ValueError('Local targets must not carry SSH identity settings')
        if 'forced_probe' in target and type(target['forced_probe']) is not bool:
            raise ValueError('Invalid fixed-command selector')
        if 'guest_id' in target:
            guest = target['guest_id']
            if type(guest) is not int or not 100 <= guest <= 999999999 or target.get('forced_probe'):
                raise ValueError('Invalid guest transport')
        if target.get('forced_probe') and not address:
            raise ValueError('Fixed SSH probe needs a remote target')
        for field, suffix in [('timers', '.timer'), ('services', '.service')]:
            units = target.get(field)
            if not isinstance(units, list) or len(units) > 1000 :
                raise ValueError('Invalid registered unit list')
            if any(not isinstance(unit, str) or not UNIT.fullmatch(unit) or not unit.endswith(suffix) for unit in units) or len(set(units)) != len(units):
                raise ValueError('Invalid registered unit name')
        exceptions = target.get('timer_exceptions', [])
        if not isinstance(exceptions, list) or len(exceptions) > 1000:
            raise ValueError('Invalid schedule exceptions')
        for exception in exceptions:
            if not isinstance(exception, dict) or set(exception) != {'unit', 'kind', 'reason'}:
                raise ValueError('Invalid schedule exception structure')
            if not isinstance(exception['unit'], str) or not UNIT.fullmatch(exception['unit']) or not exception['unit'].endswith('.timer'):
                raise ValueError('Invalid exception unit')
            if any(not isinstance(exception[k], str) or not 1 <= len(exception[k]) <= limit for k, limit in [('kind', 80), ('reason', 300)]):
                raise ValueError('Invalid exception description')
    return value

def ssh_options(target):
    """No agent, ambient config, global host-key database or automatic trust update."""
    return ['ssh', '-F', '/dev/null', '-o', 'BatchMode=yes', '-o', 'IdentitiesOnly=yes',
            '-o', 'IdentityAgent=none', '-o', 'StrictHostKeyChecking=yes',
            '-o', 'GlobalKnownHostsFile=/dev/null', '-o', 'VerifyHostKeyDNS=no',
            '-o', 'UpdateHostKeys=no', '-o', 'ConnectTimeout=5',
            '-o', 'UserKnownHostsFile=' + target['known_hosts'],
            '-i', target['identity_file'], 'root@' + target['address']]
