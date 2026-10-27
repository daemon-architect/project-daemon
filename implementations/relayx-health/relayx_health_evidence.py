"""Parse attributed RelayX health evidence without accepting incomplete coverage as healthy."""
import math
import re
CRITICAL = ('ether1', 'ether2', 'ether3', 'ether36', 'ether46', 'sfp-sfpplus1', 'sfp-sfpplus2', 'sfp-sfpplus3', 'sfp-sfpplus4')
BONDS = {'Caladan': ('ether35', 'ether36', 'ether39', 'ether40'), 'Forge-02': ('ether41', 'ether42')}
PORT = re.compile(r'(?<!\S)(ether[1-9]\d*|sfp-sfpplus[1-9]\d*|qsfpplus[1-9]\d*-[1-9]\d*)=([^/\s]+)/([^\s]*)')

def assess(message, age_seconds, max_age=720):
    """Input must already be identity-filtered by the Security Onion query."""
    result = {'version': None, 'port_count': 0, 'ports': [], 'bonds': [], 'state': 'failed', 'detail': 'No recent attributed RelayX health message indexed'}
    if not isinstance(message, str) or not message.startswith('DAEMON-RELAYX-HEALTH ether1='):
        return result
    if isinstance(age_seconds, bool) or not isinstance(age_seconds, (int, float)) or not math.isfinite(age_seconds) or not 0 <= age_seconds < max_age:
        result['detail'] = 'RelayX health message is expired or has invalid time; coverage is unverified'
        return result
    # LOG represents a terminal syslog CR/LF as #015/#012; do not treat it as a bond member.
    message = re.sub(r'(?:#015|#012)+$', '', message.rstrip('\r\n'))
    if len(message) > 8192:
        result['detail'] = 'RelayX health message exceeds the supported evidence bound'
        return result
    version = re.search(r'(?:^|\s)observer-version=(\d+)(?:\s|$)', message)
    count = re.search(r'(?:^|\s)ports=(\d+)(?:\s|$)', message)
    values = PORT.findall(message)
    names = [x[0] for x in values]
    result.update(version=int(version[1]) if version else None, port_count=len(values), ports=[{'name': n, 'state': s, 'rate': r} for n, s, r in values])
    if len(names) != len(set(names)) or not 1 <= len(values) <= 64:
        result['detail'] = 'RelayX health message has duplicate or invalid port coverage'
        return result
    if result['version'] != 2 or not count or int(count[1]) != len(values):
        result.update(state='degraded', detail='RelayX health message indexed, but current observer version or complete port count is unverified')
        return result
    groups = re.findall(r'(?:^|\s)bond:([A-Za-z0-9_.-]+)=([^\s]+)', message)
    if len(groups) != len({name for name, _ in groups}):
        result['detail'] = 'RelayX health message has duplicate bond metadata'
        return result
    memberships = {}
    for name, raw in groups:
        members = raw.rstrip(',').split(',')
        if not members or len(members) != len(set(members)) or not set(members) <= set(names):
            result['detail'] = 'RelayX bond membership is incomplete or inconsistent with reported ports'
            return result
        memberships[name] = members
    expected_bonds = {'bond-caladan': 'Caladan', 'bond-forge02': 'Forge-02'}
    if not set(expected_bonds) <= set(memberships):
        result.update(state='degraded', detail='RelayX native bond membership evidence is missing')
        return result
    required = set(CRITICAL)
    missing = required - set(names)
    if missing:
        result.update(state='degraded', detail='RelayX health message is missing required ports: ' + ', '.join(sorted(missing)))
        return result
    byname = {n: s for n, s, _ in values}
    for bond_name, label in expected_bonds.items():
        members = memberships[bond_name]
        result['bonds'].append({'name': label, 'reported': sum(p in byname for p in members), 'expected': len(members), 'carrier_up': sum(byname.get(p) == 'link-ok' for p in members)})
    degraded = any(x['carrier_up'] != x['expected'] for x in result['bonds'])
    summary = '; '.join(x['name'] + ' ' + str(x['reported']) + '/' + str(x['expected']) + ' members reported, ' + str(x['carrier_up']) + ' carrier up' for x in result['bonds'])
    result.update(state='degraded' if degraded else 'passed', detail=f'Native health indexed {age_seconds:.0f}s ago; observer v2 reports {len(values)} ports. ' + summary + '. Ethernet carrier is separate from LACP distributing state.')
    return result
