"""Collect bounded indexed-feed coverage with bounded, redacted source records and human-readable interpretation."""
import json, math, os, shlex, subprocess, time, sys, urllib.parse, urllib.request
from pathlib import Path
sys.path.insert(0, '/opt/daemon/phoenix/api')
import alert_details
import network_telemetry
import range_log_bridge
ROOT = Path('/opt/daemon/state/phoenix')
RANGE_DESTINATION_PROBE = r'''import json,pathlib,subprocess,time
p=pathlib.Path('/var/ossec/var/run/wazuh-logcollector.state')
receiver=pathlib.Path('/var/log/daemon-range-bridge.jsonl')
state=json.loads(p.read_text()) if p.exists() else {}
def entry(name):
 files=state.get(name,{}).get('files',[])
 return next((item for item in files if item.get('location')==str(receiver)),{})
global_entry=entry('global');interval_entry=entry('interval')
manager=subprocess.run(['systemctl','is-active','wazuh-manager'],capture_output=True,text=True,timeout=8).stdout.strip()
print(json.dumps({'available':bool(global_entry) and manager=='active',
 'observed_at':time.time(),'manager':manager,'receiver_file_present':receiver.exists(),
 'receiver_file_mtime':receiver.stat().st_mtime if receiver.exists() else None,
 'events_processed_since_manager_start':global_entry.get('events'),
 'events_processed_last_interval':interval_entry.get('events'),
 'delivery_drops_since_manager_start':sum(int(x.get('drops',0)) for x in global_entry.get('targets',[])),
 'scope':'Wazuh logcollector read counters for the shared isolated Range receiver; alerts require a matching rule and are a separate measure.'}))
'''

def range_destination():
    try:
        return range_log_bridge.guest(670, RANGE_DESTINATION_PROBE)
    except Exception:
        return {'available': False, 'observed_at': time.time(),
                'scope': 'Isolated Range Wazuh processing could not be verified on this check'}
PROBE = "import json,subprocess,time\ndef terms(field,size=100):\n return {'terms':{'field':field,'size':size},'aggs':{'last_seen':{'max':{'field':'@timestamp'}}}}\nq={'size':0,'track_total_hits':True,'query':{'range':{'@timestamp':{'gte':'now-24h'}}},'aggs':{'last_event':{'max':{'field':'@timestamp'}},'datasets':terms('event.dataset',40),'hosts':terms('host.name'),'hostnames':terms('host.hostname'),'agents':terms('agent.name'),'syslog_hosts':terms('log.syslog.hostname'),'host_ips':terms('host.ip'),'source_addresses':{'cardinality':{'field':'source.ip'}},'last_hour':{'filter':{'range':{'@timestamp':{'gte':'now-1h'}}}}}}\nq['aggs'].update({'cerberus': {'filter': {'bool': {'filter': [{'bool': {'should': [{'term': {'event.dataset': 'syslog.syslog'}}, {'prefix': {'event.dataset': 'opnsense.'}}, {'prefix': {'event.dataset': 'pfsense.'}}], 'minimum_should_match': 1}}], 'should': [{'wildcard': {'log.syslog.hostname': {'value': '*cerberus*', 'case_insensitive': True}}}, {'wildcard': {'host.name': {'value': '*cerberus*', 'case_insensitive': True}}}, {'term': {'source.ip': '192.168.80.1'}}, {'wildcard': {'log.source.address': {'value': '192.168.80.1:*'}}}], 'minimum_should_match': 1}}, 'aggs': {'last_seen': {'max': {'field': '@timestamp'}}, 'last_hour': {'filter': {'range': {'@timestamp': {'gte': 'now-1h'}}}}}}, 'firewall_unattributed': {'filter': {'bool': {'should': [{'term': {'log.syslog.appname': 'filterlog'}}, {'prefix': {'event.dataset': 'opnsense.'}}, {'prefix': {'event.dataset': 'pfsense.'}}], 'minimum_should_match': 1}}, 'aggs': {'last_seen': {'max': {'field': '@timestamp'}}}}, 'source_networks': {'filter': {'bool': {'should': [{'prefix': {'event.dataset': 'zeek.'}}, {'prefix': {'event.dataset': 'suricata.'}}], 'minimum_should_match': 1}}, 'aggs': {'networks': {'ip_range': {'field': 'source.ip', 'ranges': [{'key': 'Infrastructure', 'mask': '192.168.80.0/24'}, {'key': 'Lab', 'mask': '192.168.60.0/24'}, {'key': 'Sandbox', 'mask': '192.168.160.0/24'}, {'key': 'DMZ', 'mask': '192.168.70.0/24'}]}}}}})\nq['aggs']['cerberus']['aggs']['recent']={'top_hits': {'size': 5, 'sort': [{'@timestamp': {'order': 'desc'}}], '_source': ['@timestamp', 'event.dataset', 'event.action', 'event.outcome', 'host.name', 'log.syslog.hostname', 'log.syslog.appname', 'message', 'source.ip', 'source.port', 'destination.ip', 'destination.port', 'network.transport', 'network.protocol', 'rule.name', 'dns.question.name', 'dns.response_code']}}\nq['aggs']['telemetry_samples']={'filters': {'filters': {'dns': {'term': {'event.dataset': 'zeek.dns'}}, 'connections': {'term': {'event.dataset': 'zeek.conn'}}, 'detections': {'term': {'event.dataset': 'suricata.alert'}}}}, 'aggs': {'last_seen': {'max': {'field': '@timestamp'}}, 'recent': {'top_hits': {'size': 5, 'sort': [{'@timestamp': {'order': 'desc'}}], '_source': ['@timestamp', 'event.dataset', 'event.action', 'event.outcome', 'host.name', 'log.syslog.hostname', 'log.syslog.appname', 'message', 'source.ip', 'source.port', 'destination.ip', 'destination.port', 'network.transport', 'network.protocol', 'rule.name', 'dns.question.name', 'dns.response_code']}}}}\n\nfields=['@timestamp','event','host.name','log.syslog','log.source.address','message','source','destination','network','rule','dns','zeek','observer','suricata.eve.alert']\nq['aggs']['cerberus']['aggs']['recent']['top_hits'].update(size=100,_source=fields)\nq['aggs']['telemetry_samples']['aggs']['recent']['top_hits'].update(size=100,_source=fields)\nq['aggs']['telemetry_samples']['filters']['filters']['dns_responses']={'bool':{'filter':[{'term':{'event.dataset':'zeek.dns'}}], 'should':[{'exists':{'field':'dns.answers'}},{'exists':{'field':'dns.response.answers'}},{'match_phrase':{'message':'answers'}}], 'minimum_should_match':1}}\n\n\ndef endpoint_filter(field,values):\n return {'bool':{'should':[{'terms':{field:values}}]+[{'wildcard':{'message':'*'+v+'*'}} for v in values],'minimum_should_match':1}}\nq['aggs']['isolation_probes']={'filter':{'bool':{'filter':[q['aggs']['cerberus']['filter'],{'range':{'@timestamp':{'gte':'now-30m'}}},{'bool':{'should':[{'wildcard':{'message':'*,'+source+','+destination+',*'}} for source in ['192.168.20.26','192.168.70.26'] for destination in ['192.168.80.10','192.168.80.1','192.168.80.23','192.168.80.22','192.168.80.24']],'minimum_should_match':1}}]}},'aggs':{'recent':{'top_hits':{'size':100,'sort':[{'@timestamp':{'order':'desc'}}],'_source':fields}}}}\n\nq['aggs']['phoenix_audit']={'filter':{'bool':{'filter':[{'term':{'event.dataset':'syslog.syslog'}},{'terms':{'log.syslog.hostname':['ctrl-01','ctrl-01.daemon.home.arpa']}},{'match_phrase':{'message':'operation_request'}},{'match_phrase':{'message':'Phoenix'}}]}},'aggs':{'recent':{'top_hits':{'size':25,'sort':[{'@timestamp':{'order':'desc'}}],'_source':['@timestamp','message','log.syslog.hostname','host.name']}}}}\nq['aggs']['phoenix_completion']=json.loads(json.dumps(q['aggs']['phoenix_audit']).replace('operation_request','operation_completion'))\np=subprocess.run(['/usr/sbin/so-elasticsearch-query','logs-*/_search','-X','POST','-d',json.dumps(q)],capture_output=True,text=True,timeout=35)\nif p.returncode:raise RuntimeError('Security Onion query unavailable')\nx=json.loads(p.stdout)\nif 'error' in x or x.get('timed_out') or x.get('_shards',{}).get('failed'):raise RuntimeError('Coverage query incomplete')\nprint(json.dumps({'available':True,'observed_at':time.time(),'window_hours':24,'events':x.get('hits',{}).get('total',{}).get('value',0),'aggregations':x.get('aggregations',{}),'limits':['Last 24 hours of indexed logs; not a full historical archive','At most 100 names per host field and 40 datasets; terms outside these lists are omitted','Telemetry previews retain at most 100 recent source records per type and 100 answer-bearing DNS records','Network source addresses describe traffic; they are not proof of endpoint enrollment']}))\n"

def read(name, default):
    try:
        return json.loads((ROOT / name).read_text())
    except (OSError, ValueError):
        return default

def storage_health():
    """Bounded /nsm trend from MON's existing ARGUS node-exporter series."""
    base = 'http://192.168.80.22:9090/api/v1/'
    selector = '{instance="192.168.80.12:9100",mountpoint="/nsm"}'
    def query(kind, expression, **params):
        url = base + kind + '?' + urllib.parse.urlencode({'query': expression, **params})
        with urllib.request.urlopen(url, timeout=8) as response:
            result = json.load(response)
        if result.get('status') != 'success' or len(result.get('data', {}).get('result', [])) != 1:
            raise ValueError('ARGUS storage metric unavailable')
        return result['data']['result'][0]
    now = time.time()
    available = query('query', 'node_filesystem_avail_bytes' + selector)['value']
    total = query('query', 'node_filesystem_size_bytes' + selector)['value']
    sample_time, free_bytes = float(available[0]), float(available[1])
    total_bytes = float(total[1])
    if now - sample_time > 300 or not all(map(math.isfinite, (free_bytes, total_bytes))) or total_bytes <= 0:
        raise ValueError('ARGUS storage metric stale or invalid')
    history = query('query_range', 'node_filesystem_avail_bytes' + selector,
                    start=now-86400, end=now, step=1800).get('values', [])
    points = [(float(t), float(v)) for t, v in history if math.isfinite(float(v))]
    def change(hours):
        target = now - hours*3600
        matches = [(t, v) for t, v in points if abs(t-target) <= 2700]
        nearest = min(matches, key=lambda item: abs(item[0]-target)) if matches else None
        return round((free_bytes-nearest[1])/1024**3, 1) if nearest else None
    return {'available': True, 'observed_at': now, 'sampled_at': sample_time,
            'free_gib': round(free_bytes/1024**3, 1),
            'total_gib': round(total_bytes/1024**3, 1),
            'used_percent': round(100*(total_bytes-free_bytes)/total_bytes, 1),
            'change_6h_gib': change(6), 'change_24h_gib': change(24),
            'history_samples': len(points),
            'scope': 'MON Prometheus / ARGUS node exporter, /nsm. Changes include index rollover and do not predict time to full.'}

def main():
    try:
        p = subprocess.run(['ssh', '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes', '-o', 'ConnectTimeout=5', 'root@192.168.80.12', 'python3 -c ' + shlex.quote(PROBE)], capture_output=True, text=True, timeout=45)
        if p.returncode:
            raise RuntimeError('Coverage transport unavailable')
        data = alert_details.redact(network_telemetry.enrich(json.loads(p.stdout), read('cerberus-labels.json', {})))
    except Exception:
        data = read('feed-coverage-current.json', {})
        data.update(available=False, attempted_at=time.time(), error='Indexed feed lookup unavailable; previous receipt evidence retained')
    try:
        data['storage'] = storage_health()
    except Exception:
        previous = read('feed-coverage-current.json', {}).get('storage', {})
        data['storage'] = {**previous, 'available': False, 'attempted_at': time.time(),
                           'error': 'ARGUS storage trend unavailable; previous reading retained'}
    inv = read('inventory-current.json', {})
    bridge = read('range-log-bridge-current.json', {})
    windows = read('range-windows-event-current.json', {})
    lab = read('lab-security-current.json', {})
    deep = read('argus-deep-current.json', {})
    aggs = data.get('aggregations', {})
    buckets = {k: v.get('buckets', []) for k, v in aggs.items() if isinstance(v, dict) and 'buckets' in v}

    def normalize(v):
        return str(v).lower().split('.')[0]
    host_rows = []
    aliases = {100: ['argus-01'], 500: ['ca-root', 'daemon-ca-root'], 501: ['ca-issuing', 'daemon-ca-issuing'], 521: ['log-01'], 522: ['mon-01', 'mon-1', 'daemon-mon-01'], 523: ['ctrl-01'], None: ['forge-01']}
    for g in [{'vmid': None, 'name': 'FORGE-01', 'status': 'running'}] + inv.get('guests', []):
        if g.get('template'):
            continue
        name = g.get('name', '')
        vmid = g.get('vmid')
        is_lab = name.upper().startswith('RANGE-') or vmid == 103
        row = {'vmid': vmid, 'name': name, 'environment': 'lab' if is_lab else 'enterprise', 'machine_state': g.get('status'), 'route': 'Separate Lab Alerts collector' if is_lab else 'Security Onion via LOG-01 where forwarding is configured', 'indexed_events': None, 'last_received': None, 'assessment': 'Endpoint receipt not verified'}
        if is_lab:
            is_windows = vmid in {610, 611, 640, 641}
            source = windows if is_windows else bridge
            collected = next((v for v in source.get('coverage', []) if v.get('vmid') == vmid), {})
            if is_windows: row['route'] = 'Forge guest-agent Windows Event Log -> isolated Range Wazuh'
            row.update(collection=collected.get('status', 'not-reported'), collected_records=collected.get('records'), last_collected=collected.get('observed_at'))
            alerts = [a for a in lab.get('alerts', []) if str(a.get('data', {}).get('daemon', {}).get('vmid')) == str(vmid) or normalize(a.get('agent', {}).get('name', '')) == normalize(name) or str(a.get('origin_vmid')) == str(vmid) or (normalize(a.get('hostname', '')) == normalize(name))]
            if alerts:
                row.update(assessment='Attributed alert present in retained Lab Alerts sample', alert_sample_count=len(alerts), last_alert=max((str(a.get('timestamp', '')) for a in alerts)))
            elif collected.get('status') in ('collected', 'partial'):
                row['assessment'] = ('Windows Event Log collection observed; an endpoint alert is not yet verified in the retained sample' if is_windows else 'Journal collection observed; an endpoint alert is not yet verified in the retained sample')
            else:
                row['assessment'] = 'Collection or assessment gap; check guest agent / native Wazuh enrollment'
        else:
            hits = []
            for field in ['syslog_hosts', 'hosts', 'hostnames', 'agents']:
                found = [v for v in buckets.get(field, []) if normalize(v.get('key')) in {normalize(name), *aliases.get(vmid, [])}]
                if found:
                    hits = found
                    row['attribution_field'] = field
                    break
            if not hits:
                hits = [v for v in buckets.get('host_ips', []) if str(v.get('key')) in g.get('addresses', [])]
                if hits:
                    row['attribution_field'] = 'host_ips'
            if hits:
                latest = max((v.get('last_seen', {}).get('value') or 0 for v in hits))
                row.update(indexed_events=sum((v.get('doc_count', 0) for v in hits)), last_received=latest / 1000 if latest else None, assessment='Source-attributed syslog receipt verified; configured detection assessment remains separate' if row.get('attribution_field') == 'syslog_hosts' else 'Indexed records name this host; relay and sensor attribution must still be considered')
            if vmid == 100:
                row['assessment'] = 'Collector/sensor records observed; forwarded hosts may also be attributed to ARGUS'
        if vmid in {523, 522}:
            row['route'] = 'Bounded redacted journals -> LOG-01 -> Security Onion'
        if vmid == 521:
            row['route'] = 'Local rsyslog -> Security Onion'
        if vmid is None:
            row['route'] = 'Forge rsyslog -> Security Onion / LOG-01'
        if vmid == 100:
            row['route'] = 'ARGUS local collector and sensor records'
        if vmid == 500 and g.get('status') == 'stopped':
            row['assessment'] = 'Offline root CA; continuous logging is not expected while stopped'
        host_rows.append(row)
    # Physical Enterprise sources are outside Forge inventory but still have attributed logs.
    services = {x.get('id'): x for x in read('services-current.json', {}).get('services', [])}
    physical = [
        ('Cerberus', 'cerberus', 'Physical firewall', 'Cerberus -> LOG-01 -> Security Onion'),
        ('Arrakis', 'arrakis', 'Physical storage server', 'Arrakis -> LOG-01 -> Security Onion'),
        ('RelayX', 'relayx', 'Physical core switch', 'RelayX CEF/TLS -> LOG-01 -> Security Onion'),
    ]
    for name, service_id, host_type, route in physical:
        matches = [x for x in buckets.get('syslog_hosts', []) if normalize(x.get('key')) == normalize(name)]
        latest = max((x.get('last_seen', {}).get('value') or 0 for x in matches), default=0)
        service = services.get(service_id, {})
        host_rows.append({
            'vmid': None, 'name': name, 'environment': 'enterprise', 'host_type': host_type,
            'machine_state': 'reachable' if service.get('reachable') is True else 'not verified',
            'route': route, 'indexed_events': sum(x.get('doc_count', 0) for x in matches) if matches else None,
            'last_received': latest / 1000 if latest else None,
            'attribution_field': 'syslog_hosts' if matches else None,
            'assessment': 'Source-attributed syslog receipt verified' if matches else 'No source-attributed receipt in the bounded 24-hour query',
        })
    for row in host_rows:
        if row.get('environment') != 'enterprise':
            continue
        if row.get('machine_state') == 'stopped':
            row['feed_status'] = 'off'
        elif row.get('last_received'):
            row['feed_status'] = 'current' if time.time() - row['last_received'] <= 900 else 'stale'
        else:
            row['feed_status'] = 'missing'
    data.update(hosts=host_rows, range_bridge={'observed_at': bridge.get('observed_at'), 'accepted_records': bridge.get('accepted_records'), 'scope': bridge.get('scope'), 'gaps': bridge.get('gaps', [])}, windows_bridge={'observed_at': windows.get('observed_at'), 'accepted_records': windows.get('accepted_records'), 'scope': windows.get('scope'), 'coverage': windows.get('coverage', []), 'limits': windows.get('limits', [])}, range_wazuh_destination=range_destination(), lab_platform={'observed_at': lab.get('observed_at'), 'alerts_in_sample': len(lab.get('alerts', []))}, deep_evidence={k: deep.get(k) for k in ['available', 'observed_at', 'references_requested', 'references_found', 'references_unavailable', 'records_with_original_text', 'scope', 'limits']})
    temp = ROOT / 'feed-coverage-current.tmp'
    temp.write_text(json.dumps(data))
    temp.chmod(416)
    os.replace(temp, ROOT / 'feed-coverage-current.json')
if __name__ == '__main__':
    main()
