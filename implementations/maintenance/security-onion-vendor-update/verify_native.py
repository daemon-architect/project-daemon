#!/usr/bin/python3
"""Read native SO acceptance only; never return credentials, logs or event bodies."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import stat
import time


def command(args, timeout=45):
    try:
        value = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
        return value.returncode, value.stdout
    except (OSError, subprocess.TimeoutExpired):
        return 124, ''


def es(path, body=None):
    args = ['so-elasticsearch-query', path]
    if body is not None:
        args.extend(['-XPOST', '-d', json.dumps(body)])
    rc, raw = command(args)
    try:
        value = json.loads(raw) if rc == 0 else {}
    except (ValueError, TypeError):
        return False, {}
    return rc == 0 and isinstance(value, dict) and 'error' not in value, value


def collect(expected, not_before):
    result = {'observed_at': time.time(), 'expected_version': expected}
    version = Path('/etc/soversion').read_text().strip()
    result['installed_version'] = version if re.fullmatch(r'\d+\.\d+\.\d+', version) else 'invalid'
    result['resume_marker_absent'] = not Path('/etc/sopostversion').exists()
    log = Path('/root/soup.log')
    result['vendor_completion_marker_after_start'] = False
    if log.exists() and stat.S_ISREG(log.lstat().st_mode) and log.lstat().st_uid == 0 and not log.lstat().st_mode & 0o022 and log.stat().st_size <= 64 * 1024 * 1024 and log.stat().st_mtime >= not_before:
        raw = log.read_text(errors='replace')
        markers = re.findall(r'^### soup has been served at ([A-Za-z0-9:+ -]{10,96}) ###$', raw, re.M)
        if markers:
            rc, epoch = command(['date', '--date=' + markers[-1], '+%s'], 5)
            result['vendor_completion_marker_after_start'] = rc == 0 and epoch.strip().isdigit() and int(epoch.strip()) >= not_before
    rc, status = command(['so-status'], 90)
    result['native_status_rc'] = rc
    result['vendor_ready_message'] = rc == 0 and 'This onion is ready' in status
    cluster_ok, cluster = es('_cluster/health')
    result['cluster'] = {'query_ok': cluster_ok, 'status': cluster.get('status'), 'nodes': cluster.get('number_of_nodes'), 'unassigned_shards': cluster.get('unassigned_shards')}
    nodes_ok, nodes = es('_nodes?filter_path=nodes.*.version')
    result['index_versions'] = sorted({n.get('version', 'invalid') for n in nodes.get('nodes', {}).values() if isinstance(n, dict)}) if nodes_ok and isinstance(nodes.get('nodes'), dict) else []
    query = {'size': 0, 'timeout': '20s', 'track_total_hits': True, 'query': {'range': {'@timestamp': {'gte': 'now-10m'}}}, 'aggs': {'datasets': {'terms': {'field': 'event.dataset', 'size': 100}}}}
    ok, data = es('logs-*/_search?allow_partial_search_results=false', query)
    hits = data.get('hits', {})
    total = hits.get('total', {}) if isinstance(hits, dict) else {}
    if not isinstance(total, dict):
        total = {}
    aggregations = data.get('aggregations', {})
    datasets = aggregations.get('datasets', {}) if isinstance(aggregations, dict) else {}
    buckets = datasets.get('buckets', []) if isinstance(datasets, dict) else []
    if not isinstance(buckets, list):
        buckets = []
    buckets = [b for b in buckets if isinstance(b, dict) and type(b.get('doc_count')) is int and b['doc_count'] >= 0]
    shards = data.get('_shards', {})
    if not isinstance(shards, dict):
        shards = {}
    result['recent_indexing'] = {
        'query_ok': ok,
        'timed_out': data.get('timed_out'),
        'failed_shards': shards.get('failed'),
        'total': total.get('value') if isinstance(total, dict) else None,
        'total_relation': total.get('relation') if isinstance(total, dict) else None,
        'zeek_records': sum(b.get('doc_count', 0) for b in buckets if str(b.get('key', '')).startswith('zeek.')),
        'suricata_records': sum(b.get('doc_count', 0) for b in buckets if str(b.get('key', '')).startswith('suricata.')),
    }
    good_indexing = (ok and data.get('timed_out') is False and type(shards.get('failed')) is int and shards['failed'] == 0
                     and total.get('relation') == 'eq' and type(total.get('value')) is int and total['value'] > 0)
    result['vendor_application_snapshot_accepted'] = (
        version == expected and result['resume_marker_absent'] and result['vendor_completion_marker_after_start']
        and result['vendor_ready_message'] and cluster_ok and nodes_ok and cluster.get('status') == 'green'
        and type(cluster.get('unassigned_shards')) is int and cluster['unassigned_shards'] == 0 and bool(result['index_versions']) and good_indexing)
    result['whole_environment_accepted'] = False
    result['limits'] = ['Recent aggregate indexing is not every-source delivery, sustained capture-loss or malware acceptance.', 'A native vendor snapshot does not establish rollback/restore readiness or complete appliance rebuilding.']
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--expected-version', required=True)
    parser.add_argument('--not-before', required=True, type=float, help='Observed start epoch of the actual vendor transaction')
    args = parser.parse_args()
    if not re.fullmatch(r'\d+\.\d+\.\d+', args.expected_version) or not 0 < args.not_before <= time.time():
        raise ValueError('Explicit valid expected release and actual start time required')
    value = collect(args.expected_version, args.not_before)
    print(json.dumps(value))
    return 0 if value['vendor_application_snapshot_accepted'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
