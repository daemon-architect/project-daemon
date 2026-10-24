import sys,json,pathlib,time
sys.path.insert(0,'/home/operator/daemon-ops');import tls_logging as t
sys.path.insert(0,'/home/operator/daemon-ops/relayx-onion');import switch
r=pathlib.Path(__file__).parent
code=r'''import subprocess,json,pathlib
links=json.loads(subprocess.check_output(['ip','-d','-j','link'],text=True));out={'interfaces':[],'routes':{}}
for x in links:
 if not x['ifname'] in ['nic5','nic1','vmbr0','vmbr0.80','vmbr1']:continue
 p=pathlib.Path('/sys/class/net')/x['ifname']
 def rd(k):
  try:return (p/k).read_text().strip()
  except OSError:return None
 out['interfaces'].append({'name':x['ifname'],'kind':x.get('linkinfo',{}).get('info_kind'),'master':x.get('master'),'parent':x.get('link'),'vlan':x.get('linkinfo',{}).get('info_data',{}).get('id'),'carrier':rd('carrier'),'speed_mbps':rd('speed'),'mac':rd('address')})
for name,ip in [('arrakis','ARRAKIS_STORAGE_ADDRESS'),('caladan','CALADAN_STORAGE_ADDRESS')]:
 x=json.loads(subprocess.check_output(['ip','-j','route','get',ip],text=True))[0];out['routes'][name]={'device':x.get('dev'),'gateway_present':'gateway' in x}
print(json.dumps(out))'''
a=t.host('forge',code,timeout=35)
def rows(path):
 x=switch.rows(path);return [x] if isinstance(x,dict) else x
hosts=rows('/interface bridge host');ports=rows('/interface bridge port');vlans=rows('/interface bridge vlan')
for n in a['interfaces']:
 mac=n.pop('mac',None);matches=[x for x in hosts if str(x.get('mac-address','')).lower()==str(mac).lower()]
 n['switch_matches']=[{k:x.get(k) for k in ['on-interface','bridge','vid','local','dynamic']} for x in matches]
physical=next(x for x in a['interfaces'] if x['name']=='nic5');observed={x['on-interface'] for x in physical['switch_matches'] if not x.get('local')};assert len(observed)==1,'Physical NIC mapping needs review';port=next(iter(observed));assert port.startswith('sfp-sfpplus')
monitor=json.loads(switch.call(':put [:serialize to=json [/interface ethernet monitor [find where name="'+port+'"] once as-value]]'))
a['switch_uplink']={'port':port,'monitor':{k:monitor.get(k) for k in ['status','rate','full-duplex']},'bridge_port':[{k:x.get(k) for k in ['interface','bridge','pvid','hw','hw-offload','inactive','frame-types','ingress-filtering']} for x in ports if x.get('interface')==port],'vlan80':[{k:x.get(k) for k in ['vlan-ids','tagged','current-tagged','untagged','current-untagged']} for x in vlans if '80' in str(x.get('vlan-ids'))]}
a['checked_at']=time.time();a['method']='Read-only Forge kernel route/interface state and RelayX physical-MAC forwarding-table correlation, VLAN table and negotiated link monitor; no traffic or failover test.'
(r/'forge-path-evidence.json').write_text(json.dumps(a,indent=2));print(json.dumps({'checked_at':a['checked_at'],'port':a['switch_uplink']['port']}))
