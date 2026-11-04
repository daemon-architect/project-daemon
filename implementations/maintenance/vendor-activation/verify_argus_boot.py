#!/usr/bin/python3
"""Read native reboot/kernel/readiness/index evidence. No events or secrets emitted."""
import argparse
import datetime
import json
from pathlib import Path
import re
import stat
import subprocess
import time


def run(args, timeout=45):
    try:
        p = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout
    except (OSError, subprocess.TimeoutExpired):
        return 124, ''


def accepted(r):
    return (r['boot_changed'] is True and r['expected_kernel_active'] is True
            and r['expected_so_active'] is True and r['resume_marker_absent'] is True
            and r['reboot_advisory_exit'] == 0 and r['native_ready'] is True
            and r['failed_units_count'] == 0 and r['mounts_readwrite'] is True
            and r['cluster_green'] is True and r['zero_unassigned'] is True
            and r['index_query_complete'] is True
            and all(type(r[x]) is int and r[x] > 0 for x in
                    ('postboot_records', 'postboot_zeek_records', 'postboot_suricata_records')))


def collect(before_boot_id, expected_kernel, expected_so):
    now = time.time()
    boot_epoch = int(next(x.split()[1] for x in Path('/proc/stat').read_text().splitlines() if x.startswith('btime ')))
    since = datetime.datetime.fromtimestamp(boot_epoch, datetime.timezone.utc).isoformat()
    kernel = run(['uname', '-r'])[1].strip()
    needs = run(['needs-restarting', '-r'])[0]
    ready_rc, ready_text = run(['so-status'], 90)
    failed_rc, failed = run(['systemctl', '--failed', '--plain', '--no-legend'])
    mounts_ok = True
    for target in ('/', '/nsm'):
        rc, options = run(['findmnt', '-T', target, '-n', '-o', 'OPTIONS'])
        mounts_ok = mounts_ok and rc == 0 and 'rw' in options.strip().split(',')
    cluster_rc, raw = run(['so-elasticsearch-query', '_cluster/health'])
    try: cluster = json.loads(raw) if cluster_rc == 0 else {}
    except ValueError: cluster = {}
    query = {'size': 0, 'timeout': '20s', 'track_total_hits': True,
             'query': {'range': {'@timestamp': {'gte': since, 'lte': 'now'}}},
             'aggs': {'datasets': {'terms': {'field': 'event.dataset', 'size': 100}}}}
    query_rc, raw = run(['so-elasticsearch-query', 'logs-*/_search?allow_partial_search_results=false',
                         '-XPOST', '-d', json.dumps(query)])
    try: data = json.loads(raw) if query_rc == 0 else {}
    except ValueError: data = {}
    hits = data.get('hits', {}).get('total', {})
    buckets = data.get('aggregations', {}).get('datasets', {}).get('buckets', [])
    r = {'observed_at': now, 'boot_changed': Path('/proc/sys/kernel/random/boot_id').read_text().strip() != before_boot_id,
         'expected_kernel_active': kernel == expected_kernel, 'expected_kernel': expected_kernel,
         'expected_so_active': Path('/etc/soversion').read_text().strip() == expected_so,
         'expected_so': expected_so, 'resume_marker_absent': not Path('/etc/sopostversion').exists(),
         'reboot_advisory_exit': needs, 'native_ready': ready_rc == 0 and 'This onion is ready' in ready_text,
         'failed_units_count': len(failed.strip().splitlines()) if failed_rc == 0 else -1,
         'mounts_readwrite': mounts_ok, 'cluster_green': cluster_rc == 0 and cluster.get('status') == 'green',
         'zero_unassigned': type(cluster.get('unassigned_shards')) is int and cluster['unassigned_shards'] == 0,
         'index_query_complete': query_rc == 0 and data.get('timed_out') is False
                and type(data.get('_shards', {}).get('failed')) is int and data['_shards']['failed'] == 0
                and hits.get('relation') == 'eq',
         'postboot_records': hits.get('value'),
         'postboot_zeek_records': sum(x.get('doc_count', 0) for x in buckets if x.get('key', '').startswith('zeek.')),
         'postboot_suricata_records': sum(x.get('doc_count', 0) for x in buckets if x.get('key', '').startswith('suricata.')),
         'limits': ['Postboot event time does not prove every source, ingestion latency, lossless capture or malware absence.',
                    'Vendor transaction, Fleet/source delivery and isolated restore require separate evidence.']}
    r['postboot_snapshot_accepted'] = accepted(r)
    return r


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--before-boot-id-file', required=True)
    p.add_argument('--expected-kernel', required=True)
    p.add_argument('--expected-so', required=True)
    a = p.parse_args()
    try:
        f = Path(a.before_boot_id_file); s = f.lstat()
        if not stat.S_ISREG(s.st_mode) or s.st_uid != 0 or s.st_mode & 0o077 or s.st_size > 64:
            raise ValueError('Protected before-boot file required')
        before = f.read_text().strip()
        if not re.fullmatch(r'[0-9a-f-]{36}', before) or not re.fullmatch(r'[A-Za-z0-9._+-]{4,128}', a.expected_kernel):
            raise ValueError('Invalid native identifiers')
        if not re.fullmatch(r'\d+\.\d+\.\d+', a.expected_so):
            raise ValueError('Explicit expected release required')
        result = collect(before, a.expected_kernel, a.expected_so)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, StopIteration):
        print(json.dumps({'postboot_snapshot_accepted': False, 'native_reader_incomplete': True}))
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0 if result['postboot_snapshot_accepted'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
