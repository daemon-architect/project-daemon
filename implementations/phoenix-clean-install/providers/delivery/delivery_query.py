#!/usr/bin/python3
"""Read-only bounded Security Onion canary query; never return raw log messages."""
import datetime
import json
import re
import subprocess
import sys
import time

STREAMS = 'logs-syslog-so,logs-system.auth-default,logs-system.syslog-default/_search'


def canonical(value):
    return str(value or '').lower().rstrip('.').split('.')[0]


def field(value, path):
    for part in path.split('.'):
        if not isinstance(value, dict):
            return None
        value = value.get(part)
    return value


def validate(probes, now):
    if not isinstance(probes, dict) or not 1 <= len(probes) <= 16:
        raise ValueError('Invalid probe count')
    for name, probe in probes.items():
        if not re.fullmatch(r'[A-Za-z0-9_-]{1,64}', name):
            raise ValueError('Invalid source name')
        if not re.fullmatch(r'[a-f0-9]{32}', probe.get('probe_id', '')):
            raise ValueError('Invalid marker')
        if not 0 <= now - float(probe['started_at']) < 1800:
            raise ValueError('Probe outside freshness window')
        hostname = probe.get('expected_hostname', '')
        if not re.fullmatch(r'[A-Za-z0-9_.-]{1,253}', hostname):
            raise ValueError('Invalid source identity')


def complete_response(data):
    if not isinstance(data,dict) or data.get('timed_out') is not False or data.get('error'):
        return False
    shards=data.get('_shards',{})
    if not isinstance(shards,dict):return False
    total,successful,failed=(shards.get(k) for k in ['total','successful','failed'])
    if any(type(x) is not int for x in [total,successful,failed]) or total<=0 or failed!=0 or successful!=total:return False
    hits=data.get('hits',{})
    if not isinstance(hits,dict) or not isinstance(hits.get('hits'),list):return False
    count=hits.get('total')
    if isinstance(count,dict):
        if count.get('relation')!='eq':return False
        count=count.get('value')
    if type(count) is not int or not 0<=count<=100 or len(hits['hits'])!=count:return False
    return all(isinstance(x,dict) and isinstance(x.get('_source'),dict) and isinstance(x['_source'].get('message'),str) for x in hits['hits'])


def classify(probes, data):
    partial = not complete_response(data)
    candidates=data.get('hits',{}).get('hits',[]) if isinstance(data,dict) and isinstance(data.get('hits'),dict) else []
    candidates=candidates if isinstance(candidates,list) else []
    rows = {}
    for name, probe in probes.items():
        indexed, matched, paths = 0, False, set()
        for hit in candidates:
            if not isinstance(hit,dict):continue
            source = hit.get('_source', {})
            if not isinstance(source,dict) or not isinstance(source.get('message'),str):continue
            if probe['probe_id'] not in str(source.get('message', '')):
                continue
            indexed += 1
            origin = field(source, 'log.syslog.hostname')
            host = field(source, 'host.name')
            same = canonical(probe['expected_hostname']) in (canonical(origin), canonical(host))
            matched = matched or same
            if same:
                dataset = str(field(source, 'event.dataset') or '')
                if origin:
                    paths.add('parsed-syslog')
                if dataset.startswith(('system.', 'journald.')):
                    paths.add('host-log')
                if not origin and not dataset.startswith(('system.', 'journald.')):
                    paths.add('other-log-path')
        state = 'verified' if indexed and matched and not partial else 'identity-review' if indexed and not partial else 'unverified'
        rows[name] = {'state': state, 'indexed_count': indexed,
                      'source_identity_matched': matched, 'partial': partial,
                      'observed_paths': sorted(paths)}
    return rows


def main():
    now = time.time()
    probes = json.load(sys.stdin)
    validate(probes, now)
    earliest = min(float(p['started_at']) for p in probes.values()) - 300
    query = {'size': 100, 'track_total_hits': 101, 'timeout': '6s', 'query': {'bool': {
        'filter': [{'range': {'@timestamp': {'gte': datetime.datetime.fromtimestamp(earliest, datetime.timezone.utc).isoformat()}}}],
        'should': [{'wildcard': {'message': {'value': '*' + p['probe_id'] + '*'}}} for p in probes.values()],
        'minimum_should_match': 1}},
        '_source': ['message', 'host.name', 'log.syslog.hostname', 'event.dataset']}
    try:
        result = subprocess.run(['so-elasticsearch-query', STREAMS, '-X', 'POST', '-d', json.dumps(query)],
                                capture_output=True, text=True, timeout=12)
        if result.returncode or len(result.stdout) > 1_000_000:
            raise RuntimeError('Query failed or exceeded response bound')
        data = json.loads(result.stdout)
        if data.get('error') or not isinstance(data.get('hits'), dict):
            raise RuntimeError('Invalid query response')
        rows = classify(probes, data)
    except Exception:
        rows = {name: {'state': 'query-failed', 'source_identity_matched': False} for name in probes}
    print(json.dumps({'checked_at': time.time(), 'sources': rows}))


if __name__ == '__main__':
    main()
