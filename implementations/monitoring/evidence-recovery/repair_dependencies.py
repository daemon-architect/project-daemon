#!/usr/bin/env python3
"""Correct node ownership and distinguish expected inactivity from broken monitoring."""
import ast,hashlib,json,pathlib,shutil,subprocess,time
SELECTOR='''def content_node(storage):
    nodes = [x for x in storage.get('config', {}).get('nodes', '').split(',') if x]
    selected = 'forge-01' if not nodes or 'forge-01' in nodes else nodes[0]
    return inventory_node(selected)

'''
def inventory_patch(s):
 tree=ast.parse(s);n=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PROXMOX_READ_SCRIPT' for t in n.targets));v=ast.literal_eval(n.value)
 old="def contents(s):\n    data = get('/nodes/forge-01/storage/' + s['storage'] + '/content')"
 new=SELECTOR+"def contents(s):\n    node = content_node(s)\n    s['content_node'] = node\n    data = get('/nodes/' + node + '/storage/' + s['storage'] + '/content')"
 assert v.count(old)==1;v=v.replace(old,new);compile(v,'remote_inventory','exec')
 s=s[:n.value.col_offset + sum(len(x) for x in s.splitlines(True)[:n.value.lineno-1])]+repr(v)+s[n.value.end_col_offset + sum(len(x) for x in s.splitlines(True)[:n.value.end_lineno-1]):]
 compile(s,'inventory','exec');return s
HELPERS='''def normalized_evidence(name, data):
 if name == 'storage' and isinstance(data.get('errors'), list):
  data=dict(data);data['errors']=[e for e in data['errors'] if e != 'No known data errors']
 return data

def expected_offline(name, inventory, now):
 if name != 'scanner' or check(inventory,240,now):return False
 return any(g.get('vmid')==680 and g.get('name')=='RANGE-SRV-SCAN01' and g.get('status')=='stopped' for g in inventory.get('guests',[]))

'''
def watchdog_patch(s):
 assert 'def normalized_evidence' not in s;s=s.replace('def main():',HELPERS+'def main():',1)
 old="d=read(STATE/file);issues=problems(d,ttl,nested,now)"
 new="d=normalized_evidence(name,read(STATE/file))\n   if expected_offline(name,read(STATE/'inventory-current.json'),now):\n    rows.append({'name':name,'unit':unit,'observed_at':epoch(d.get('observed_at')),'max_age_seconds':ttl,'issues':[],'state':'expected_offline','action':'Range scanner is stopped; no current scan coverage claimed and no power action permitted'});continue\n   issues=problems(d,ttl,nested,now)"
 assert s.count(old)==1;s=s.replace(old,new).replace("all(x['state']=='healthy' for x in rows)","all(x['state'] in ['healthy','expected_offline'] for x in rows)")
 compile(s,'watchdog','exec');return s

def main():
 inv=pathlib.Path('/opt/daemon/phoenix/api/infrastructure_inventory.py');wd=pathlib.Path('/usr/local/sbin/daemon-coverage-freshness')
 assert hashlib.sha256(inv.read_bytes()).hexdigest()=='e55530704b4319ed700c50c10deaa4f685017d916114c8a331e59ff48b5b99d4'
 changes={inv:inventory_patch(inv.read_text()),wd:watchdog_patch(wd.read_text())};cp=pathlib.Path('/var/backups/daemon')/('monitoring-dependencies-'+str(time.time_ns()));cp.mkdir(mode=0o700)
 for p,s in changes.items():shutil.copy2(p,cp/p.name);p.write_text(s)
 print(json.dumps({'checkpoint':str(cp),'inventory_node_selection':True,'zfs_success_message_normalized':True,'offline_range_scanner_explicit':True,'service_restarts':False}))
if __name__=='__main__':main()
