"""Bounded Windows Event Log collection through Forge QGA into isolated Range Wazuh."""
import datetime, hashlib, json, os, shlex, subprocess, sys, time, xml.etree.ElementTree as ET
from pathlib import Path
sys.path.insert(0, '/opt/daemon/phoenix/api')
import alert_details
import range_log_bridge as bridge
ROOT = Path('/opt/daemon/state/phoenix')
TARGETS = (610, 611, 640, 641)
CHANNELS = {'Security': 80, 'System': 40, 'Application': 40,
            'Microsoft-Windows-PowerShell/Operational': 48}
MAX_DRAIN_PASSES = 6
def query_channel(vmid, channel, limit, previous):
    # Native wevtutil avoids PowerShell script-block logging caused by the collector itself.
    query = f'*[System[EventRecordID > {previous}]]' if previous else '*'
    if channel == 'Application':
        # Guest-agent health polling writes an Event ID 1 entry for every call.
        # Preserve other Application events and any other qemu-ga event ID.
        query = (f"*[System[(EventRecordID > {previous}) and "
                 "((Provider[@Name!='qemu-ga']) or (EventID!=1))]]")
    direction = 'false' if previous else 'true'
    # PowerShell 4104 repeats long script text in RenderedXml. Native XML keeps
    # the structured ScriptBlockText once, so twice as many records fit in QGA.
    output_format = 'xml' if channel == 'Microsoft-Windows-PowerShell/Operational' else 'RenderedXml'
    args = ['wevtutil.exe', 'qe', channel, '/q:' + query, '/c:' + str(limit),
            '/rd:' + direction, '/f:' + output_format, '/e:Events']
    command = ('qm guest exec ' + str(vmid) + ' --timeout 35 -- ' +
               ' '.join(shlex.quote(arg) for arg in args))
    p = subprocess.run(['ssh', '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes',
                        '-o', 'ConnectTimeout=5', 'root@192.168.80.10', command],
                       capture_output=True, text=True, timeout=48)
    if p.returncode: raise RuntimeError('Windows guest-agent transport unavailable')
    result = json.loads(p.stdout)
    if not result.get('exited') or result.get('exitcode') or result.get('out-truncated'):
        raise RuntimeError('Windows native event query incomplete')
    xml = result.get('out-data') or ''
    if len(xml) > 800000: raise RuntimeError('Windows event batch exceeded XML bound')
    root = ET.fromstring(xml)
    if root.tag != 'Events' or len(root) > limit: raise RuntimeError('Windows event XML invalid')
    events = []
    for event in root:
        system = event.find('{*}System')
        if system is None: raise RuntimeError('Windows event System metadata missing')
        def value(name):
            node = system.find('{*}' + name)
            return (node.text or '') if node is not None else ''
        record_id = int(value('EventRecordID'))
        event_id = int(value('EventID'))
        created = system.find('{*}TimeCreated')
        when = created.attrib.get('SystemTime', '') if created is not None else ''
        provider = system.find('{*}Provider')
        rendering = event.find('{*}RenderingInfo')
        message = rendering.findtext('{*}Message', default='') if rendering is not None else ''
        level = rendering.findtext('{*}Level', default='') if rendering is not None else ''
        fields = {}
        for node in event.findall('{*}EventData/{*}Data')[:24]:
            key = node.attrib.get('Name', '')
            if key and len(key) <= 80: fields[key] = (node.text or '')[:256]
        if output_format == 'xml':
            script = event.find("{*}EventData/{*}Data[@Name='ScriptBlockText']")
            if script is not None and script.text:
                part = fields.get('MessageNumber', '1')
                total = fields.get('MessageTotal', '1')
                message = f'PowerShell script block, part {part}/{total}: ' + script.text[:1470]
            else:
                message = f'PowerShell event {event_id} from {provider.attrib.get("Name", "unknown") if provider is not None else "unknown"}'
        events.append({'channel': channel, 'record_id': record_id, 'event_id': event_id,
                       'provider': provider.attrib.get('Name', '') if provider is not None else '',
                       'level': level, 'machine': value('Computer'), 'time_utc': when,
                       'message': message[:1536], 'fields': fields})
    events.sort(key=lambda event: event['record_id'])
    latest = max((event['record_id'] for event in events), default=previous)
    if not previous:
        cutoff = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=10)
        recent = []
        for event in events:
            try: observed = datetime.datetime.fromisoformat(event['time_utc'].replace('Z', '+00:00'))
            except ValueError: continue
            if observed >= cutoff: recent.append(event)
        events = recent
    return events, {'name': channel, 'available': True, 'latest': latest,
                    'count': len(events), 'queried': len(root), 'batch_full': len(root) == limit,
                    'initial_cursor': latest if not previous else None}
def run_guest(vmid, cursors):
    records = []
    channels = []
    for channel, limit in CHANNELS.items():
        previous = int(cursors.get(channel, 0))
        assert previous >= 0
        for attempt in range(2):
            try:
                rows, report = query_channel(vmid, channel, limit if attempt == 0 else max(8, limit // 2), previous)
                records.extend(rows); channels.append(report)
                break
            except Exception as error:
                if attempt == 0:
                    time.sleep(1)
                else:
                    channels.append({'name': channel, 'available': False, 'latest': None,
                                     'count': 0, 'batch_full': False, 'initial_cursor': None,
                                     'error_type': type(error).__name__})
    if not any(c['available'] for c in channels):
        raise RuntimeError('All Windows event channels unavailable')
    return {'records': records, 'channels': channels}
def classify(channel, event_id):
    if channel == 'Security':
        if event_id in (4625, 4771, 4776, 4740): return 'authentication-failure'
        if event_id in (4720, 4722, 4723, 4724, 4725, 4726, 4732, 4733, 4756, 4757): return 'account-change'
        if event_id in (4672, 4688, 4697, 4698, 1102): return 'privileged-or-process-activity'
        return 'security-audit'
    if channel == 'System' and event_id in (7000, 7001, 7009, 7011, 7031, 7034): return 'service-failure'
    return 'system-event' if channel == 'System' else 'application-event'
def atomic(path, data):
    temp = path.with_suffix('.tmp')
    with temp.open('w') as f:
        json.dump(data, f, separators=(',', ':'))
        f.flush(); os.fsync(f.fileno())
    temp.chmod(0o640); os.replace(temp, path)
def main():
    ROOT.mkdir(exist_ok=True)
    statepath = ROOT / 'range-windows-event-cursors.json'
    try: state = json.loads(statepath.read_text())
    except (OSError, ValueError): state = {}
    guests = bridge.forge("import subprocess,json;print(subprocess.check_output(['pvesh','get','/cluster/resources','--type','vm','--output-format','json'],text=True))")
    inventory = {int(g['vmid']): g for g in guests}
    coverage = []
    accepted_total = 0
    for vmid in TARGETS:
        guest = inventory.get(vmid, {})
        item = {'vmid': vmid, 'hostname': guest.get('name'), 'route': 'Forge guest agent to isolated Range Wazuh', 'records': 0}
        if not str(guest.get('name', '')).startswith('RANGE-') or guest.get('template') or guest.get('status') != 'running':
            item['status'] = 'not-running-or-ineligible'; coverage.append(item); continue
        previous = state.get(str(vmid), {})
        try:
            combined = {}
            passes = 0
            for passes in range(1, MAX_DRAIN_PASSES + 1):
                result = run_guest(vmid, previous)
                rows = result['records']
                if len(rows) > sum(CHANNELS.values()): raise RuntimeError('Windows event batch exceeded bound')
                events = []
                pending = dict(previous)
                for row in rows:
                    channel = row.get('channel')
                    if channel not in CHANNELS: raise RuntimeError('Unexpected Windows event channel')
                    record_id = int(row['record_id'])
                    pending[channel] = max(int(pending.get(channel, 0)), record_id)
                    identity = f'{vmid}:{channel}:{record_id}'
                    event = {'daemon': {'environment': 'lab', 'hostname': guest['name'], 'vmid': vmid,
                                        'source': 'windows-event-log', 'transport': 'Forge guest agent',
                                        'compartment': 'enterprise-lab',
                                        'event_id': hashlib.sha256(identity.encode()).hexdigest(),
                                        'category': classify(channel, int(row['event_id']))},
                             'windows': {'channel': channel, 'record_id': record_id, 'event_id': int(row['event_id']),
                                         'provider': str(row.get('provider') or '')[:180],
                                         'level': str(row.get('level') or '')[:40],
                                         'machine': str(row.get('machine') or '')[:180],
                                         'fields': row.get('fields') or {}},
                             'timestamp': row.get('time_utc'), 'message': str(row.get('message') or '')[:1536]}
                    events.append(alert_details.redact(event))
                if events:
                    receipt = bridge.guest(670, bridge.RECEIVER, events)
                    if receipt.get('accepted') != len(events): raise RuntimeError('Range collector receipt mismatch')
                for channel in result['channels']:
                    if channel.get('initial_cursor') is not None:
                        name = channel['name']
                        pending[name] = max(int(pending.get(name, 0)), int(channel['initial_cursor']))
                    name = channel['name']
                    old = combined.get(name, {})
                    combined[name] = {'name': name, 'available': bool(channel.get('available')),
                                      'latest_read': channel.get('latest'),
                                      'collected': int(old.get('collected', 0)) + channel.get('count', 0),
                                      'batch_full': bool(channel.get('batch_full'))}
                if pending != previous:
                    state[str(vmid)] = pending
                    atomic(statepath, state)
                previous = pending
                item['records'] += len(events)
                accepted_total += len(events)
                if not any(c.get('batch_full') for c in result['channels']): break
            channels = list(combined.values())
            item.update(status='collected' if all(c.get('available') for c in channels) else 'partial',
                        observed_at=time.time(), drain_passes=passes, channels=channels)
        except Exception:
            item['status'] = 'guest-agent-query-or-collector-unavailable'
        coverage.append(item)
    atomic(ROOT / 'range-windows-event-current.json',
           {'observed_at': time.time(), 'accepted_records': accepted_total, 'coverage': coverage,
            'scope': 'Bounded incremental Security, System, Application and PowerShell events via native wevtutil and Forge guest agent; original event logs remain in each VM.',
            'limits': ['Initial collection covers at most ten recent minutes per channel',
                       'A full per-cycle batch may indicate backlog; source log retention can leave gaps during sustained high volume',
                       'Application collection excludes qemu-ga Event ID 1 guest-agent call diagnostics; other provider events and qemu-ga event IDs remain eligible',
                       'Delivery to the isolated Wazuh input is not proof that every source event generated an alert']})
    print(json.dumps({'accepted_records': accepted_total,
                      'collected_guests': sum(c['status'] in ('collected', 'partial') for c in coverage),
                      'partial_guests': sum(c['status'] == 'partial' for c in coverage),
                      'failed_guests': sum(c['status'] == 'guest-agent-query-or-collector-unavailable' for c in coverage)}))
if __name__ == '__main__': main()
