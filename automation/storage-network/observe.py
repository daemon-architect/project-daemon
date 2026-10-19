"""Read-only NAS network observations; deliberately excludes addresses and MACs."""
import json,pathlib,subprocess,time

def collect(route_target):
 links=json.loads(subprocess.check_output(['ip','-d','-j','link','show'],text=True,timeout=8))
 addresses=json.loads(subprocess.check_output(['ip','-j','address'],text=True,timeout=8))
 byindex={x['ifindex']:x['ifname'] for x in links}
 configured={x['ifname']:any(a['family']=='inet' for a in x.get('addr_info',[])) for x in addresses}
 out={'available':True,'observed_at':time.time(),'interfaces':[],'vlans':[],'bonds':[]}
 for x in links:
  name=x['ifname'];p=pathlib.Path('/sys/class/net')/name
  def read(k):
   try:return (p/k).read_text().strip()
   except OSError:return None
  kind=x.get('linkinfo',{}).get('info_kind')
  if kind=='vlan':out['vlans'].append({'name':name,'tag':x['linkinfo'].get('info_data',{}).get('id'),'parent':x.get('link') or byindex.get(x.get('link_index'))})
  if (p/'bonding').exists():out['bonds'].append({'name':name,'mode':read('bonding/mode'),'members':(read('bonding/slaves') or '').split()})
  if not (p/'device').exists():continue
  speed=read('speed')
  out['interfaces'].append({'name':name,'state':read('operstate'),'carrier':read('carrier')=='1','speed_mbps':int(speed) if speed and speed.isdigit() else None,'mtu':x.get('mtu'),'ipv4_configured':configured.get(name,False),'rx_errors':int(read('statistics/rx_errors') or 0),'tx_errors':int(read('statistics/tx_errors') or 0),'rx_dropped':int(read('statistics/rx_dropped') or 0),'tx_dropped':int(read('statistics/tx_dropped') or 0)})
 route=json.loads(subprocess.check_output(['ip','-j','route','get',route_target],text=True,timeout=8))
 out['storage_route_interface']=route[0].get('dev') if route else None
 out['source']='Arrakis kernel interface, VLAN and route observations; no active traffic test'
 return out
