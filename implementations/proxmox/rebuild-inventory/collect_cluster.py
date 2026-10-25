#!/usr/bin/env python3
"""Read-only Proxmox rebuild inputs, explicitly excluding notes, secrets and addresses."""
import json
import re
import subprocess
import time


def get(path, *args):
    return json.loads(subprocess.check_output(
        ['pvesh', 'get', path, *args, '--output-format', 'json'],
        text=True, stderr=subprocess.PIPE, timeout=30))


def fields(obj, names):
    return {k: obj[k] for k in names if k in obj}


def collect():
    out = {'observed_at': time.time(), 'nodes': [], 'guests': [], 'storage': []}
    for node in get('/nodes'):
        name = node['node']
        if not re.fullmatch(r'[a-zA-Z0-9-]+', name):
            raise ValueError('Invalid node name')
        row = fields(node, ['node', 'status', 'maxcpu', 'maxmem'])
        try:
            row['version'] = fields(get('/nodes/' + name + '/version'), ['version', 'release'])
            row['interfaces'] = [fields(x, ['iface', 'type', 'active', 'autostart',
                'bridge_ports', 'bridge_vlan_aware', 'bridge_vids', 'bond_mode',
                'bond_slaves', 'slaves', 'bond_xmit_hash_policy', 'mtu', 'vlan-id', 'vlan-raw-device'])
                for x in get('/nodes/' + name + '/network')]
        except Exception as e:
            row['details_missing'] = type(e).__name__
        out['nodes'].append(row)
    for item in get('/storage'):
        out['storage'].append(fields(item, ['storage', 'type', 'content', 'nodes', 'shared', 'disable']))
    for guest in get('/cluster/resources', '--type', 'vm'):
        row = fields(guest, ['vmid', 'name', 'node', 'type', 'status', 'template', 'maxcpu', 'maxmem', 'maxdisk'])
        if guest['type'] != 'qemu':
            row['configuration_missing'] = 'Non-QEMU guest needs a separate collector'
            out['guests'].append(row)
            continue
        base = '/nodes/' + guest['node'] + '/qemu/' + str(guest['vmid'])
        cfg = get(base + '/config')
        row['configuration'] = fields(cfg, ['cores', 'sockets', 'memory', 'balloon', 'cpu', 'bios',
            'machine', 'ostype', 'scsihw', 'boot', 'onboot', 'startup', 'agent', 'protection'])
        row['disks'] = []
        row['networks'] = []
        for key, value in cfg.items():
            if not isinstance(value, str):
                continue
            parts = value.split(',')
            options = dict(p.split('=', 1) for p in parts[1:] if '=' in p)
            if re.fullmatch(r'(scsi|sata|virtio|ide|efidisk|tpmstate)\d+', key):
                storage = parts[0].split(':', 1)[0] if ':' in parts[0] else 'NO_STORAGE_REFERENCE'
                row['disks'].append({'slot': key, 'storage': storage,
                    **fields(options, ['size', 'discard', 'iothread', 'ssd', 'cache', 'media', 'backup', 'ro'])})
            if re.fullmatch(r'net\d+', key):
                row['networks'].append({'slot': key, 'model': parts[0].split('=', 1)[0],
                    **fields(options, ['bridge', 'tag', 'firewall', 'link_down', 'queues', 'mtu'])})
        # Report dependency presence without exporting arbitrary mount names or paths.
        row['external_directory_mapping_count'] = sum(k.startswith('virtiofs') for k in cfg)
        row['pci_passthrough_count'] = sum(k.startswith('hostpci') for k in cfg)
        row['os_evidence'] = {'status': 'MISSING', 'reason': 'Guest stopped, template, or guest-agent query unavailable'}
        agent_enabled = str(cfg.get('agent', '')).split(',')[0] in ('1', 'enabled=1')
        if guest.get('status') == 'running' and not guest.get('template') and agent_enabled:
            try:
                info = get(base + '/agent/get-osinfo')
                if isinstance(info.get('result'), dict):
                    info = info['result']
                selected = fields(info, ['id', 'name', 'version', 'version-id', 'pretty-name', 'kernel-release', 'kernel-version', 'machine'])
                row['os_evidence'] = {'status': 'VERIFIED' if selected else 'MISSING', 'fields': selected}
            except Exception as e:
                row['os_evidence']['error_type'] = type(e).__name__
        out['guests'].append(row)
    out['limits'] = ['Addresses, notes, identities, volume paths and mount names intentionally excluded',
        'Stopped guests are not powered on; configured ostype is not proof of installed OS',
        'Native NAS witness VM and physical appliance OS inventory are separate evidence',
        'External directory mapping contents require separately sanitized deployment templates',
        'Inventory is not a successful clean rebuild or migration test']
    return out


if __name__ == '__main__':
    print(json.dumps(collect(), indent=2))
