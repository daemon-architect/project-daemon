#!/usr/bin/python3
"""Read private RouterOS snapshots; emit only count/version/boolean evidence."""
import argparse
import json
import re

FIELDS = {
    'bridges': ('name', 'vlan-filtering', 'protocol-mode', 'igmp-snooping', 'fast-forward', 'dhcp-snooping', 'disabled'),
    'ports': ('interface', 'bridge', 'pvid', 'frame-types', 'ingress-filtering', 'hw', 'learning', 'disabled', 'tag-stacking', 'isolate-port'),
    'vlans': ('bridge', 'vlan-ids', 'tagged', 'untagged', 'disabled'),
    'bonds': ('name', 'mode', 'slaves', 'link-monitoring', 'mii-interval', 'transmit-hash-policy', 'lacp-rate', 'min-links', 'disabled'),
    'logging': ('topics', 'action', 'prefix', 'disabled'),
}


def truth(value):
    return value is True or isinstance(value, str) and value.lower() in ('true', 'yes', '1')


def norm(value):
    if isinstance(value, list):
        return sorted(norm(x) for x in value)
    if isinstance(value, bool):
        return str(value).lower()
    if isinstance(value, (str, int, float)):
        return str(value)
    raise ValueError('Unsupported snapshot value')


def rows(data, key):
    value = data.get(key)
    if not isinstance(value, list) or not all(isinstance(x, dict) for x in value):
        raise ValueError('Missing or invalid snapshot section')
    return value


def intent(data, key):
    values = rows(data, key)
    if key in ('bridges', 'ports', 'vlans') and not values:
        raise ValueError('Required switching baseline is empty')
    configured = [row for row in values if not truth(row.get('dynamic', False))]
    required = {'bridges': ('name',), 'ports': ('interface', 'bridge'),
                'vlans': ('bridge', 'vlan-ids'), 'bonds': ('name', 'mode', 'slaves'),
                'logging': ('topics', 'action')}[key]
    if key in ('bridges', 'ports', 'vlans') and not configured:
        raise ValueError('Required configured baseline is empty')
    if any(any(f not in row or row[f] in ('', None, []) for f in required) for row in configured):
        raise ValueError('Missing required configured identity')
    return sorted(json.dumps({f: norm(row[f]) for f in FIELDS[key] if f in row}, sort_keys=True)
                  for row in configured)


def running(data):
    return {x['name'] for x in rows(data, 'interfaces')
            if isinstance(x.get('name'), str) and x['name'].startswith(('ether', 'sfp', 'qsfp'))
            and truth(x.get('running', False))}


def compare(before, after, expected_version):
    if not re.fullmatch(r'\d+\.\d+(?:\.\d+)?', expected_version):
        raise ValueError('Explicit numeric target version required')
    checks = {key: intent(before, key) == intent(after, key) for key in FIELDS}
    old, new = running(before), running(after)
    if not old:
        raise ValueError('No running physical baseline')
    resource = rows(after, 'resource')
    update = rows(after, 'update')
    version_ok = (len(resource) == len(update) == 1 and resource[0].get('version') == expected_version
                  and update[0].get('installed-version') == expected_version)
    return {'expected_version': expected_version, 'expected_version_active': version_ok,
            'switching_intent_preserved': checks,
            'running_physical_before': len(old), 'running_physical_after': len(new),
            'previous_running_physical_links_missing_count': len(old - new),
            'new_running_physical_links_count': len(new - old),
            'counts': {k: len(rows(after, k)) for k in FIELDS},
            'accepted': version_ok and all(checks.values()) and not old - new,
            'limits': ['Compared selected configured fields and physical carrier only.',
                       'No end-to-end client, throughput, log ingestion or RouterBOOT acceptance.']}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--before', required=True)
    parser.add_argument('--after', required=True)
    parser.add_argument('--expected-version', required=True)
    a = parser.parse_args()
    try:
        with open(a.before) as stream:
            before = json.load(stream)
        with open(a.after) as stream:
            after = json.load(stream)
        result = compare(before, after, a.expected_version)
    except (OSError, ValueError, TypeError, KeyError):
        print(json.dumps({'accepted': False, 'snapshot_invalid': True}))
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0 if result['accepted'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
