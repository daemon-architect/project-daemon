# Additive cluster inventory. Existing guest and recovery records remain unchanged.
cluster_hosts = []
for member in get('/nodes') or []:
    name = member.get('node', '')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9.-]{0,62}', name):
        continue
    record = {'node': name, 'status': member.get('status', 'unknown'),
              'observed_at': datetime.now(timezone.utc).isoformat(),
              'execution_enabled': False}
    if record['status'] == 'online':
        details = get('/nodes/' + name + '/status') or {}
        record['host'] = {k: details[k] for k in ('cpuinfo', 'current-kernel', 'memory', 'pveversion', 'rootfs', 'uptime') if k in details}
        record['storage'] = [{k: row[k] for k in ('storage','type','active','enabled','used','avail','total','shared','content') if k in row} for row in (get('/nodes/' + name + '/storage') or [])]
        record['network'] = [{k: row[k] for k in ('iface','type','active','autostart','bond_mode','bond_slaves','bridge_ports','vlan-id','vlan-raw-device','mtu') if k in row} for row in (get('/nodes/' + name + '/network') or [])]
    cluster_hosts.append(record)
