"""Strict, non-secret site-definition schema; no observed/live-state fields."""
import ipaddress,re
PRIVATE=[ipaddress.ip_network(x) for x in ['10.0.0.0/8','172.16.0.0/12','192.168.0.0/16']]
ENV={'Enterprise','Range','Sandbox','DMZ'}
def text(value,maxlen=500):
 if not isinstance(value,str) or not 1<=len(value)<=maxlen or any(ord(c)<32 for c in value):raise ValueError('Invalid definition text')
 return value
def fields(value,allowed,required=()):
 if not isinstance(value,dict) or set(value)-set(allowed) or not set(required)<=set(value):raise ValueError('Unexpected definition fields')
def address(value):
 ip=ipaddress.IPv4Address(value)
 if not any(ip in n for n in PRIVATE):raise ValueError('Only private site addresses are permitted')
 return ip
def bridge(value):
 if not isinstance(value,str) or not re.fullmatch(r'vmbr[0-9]{1,3}',value):raise ValueError('Invalid bridge')
def validate(value):
 fields(value,{'schema','configuration_kind','zones','capture_feed'},{'schema','configuration_kind','zones','capture_feed'})
 if value['schema']!='daemon.network-topology.v1' or value['configuration_kind']!='site_definition':raise ValueError('Expected a site definition')
 if not isinstance(value['zones'],list) or not 1<=len(value['zones'])<=32:raise ValueError('Invalid zone count')
 seen=set();asset_ids=set()
 for z in value['zones']:
  fields(z,{'name','environment','bridge','vlan','subnet','host_only','gateway','purpose','assets'},{'name','environment','bridge','vlan','subnet','host_only','purpose'})
  text(z['name'],100);text(z['purpose']);bridge(z['bridge'])
  if z['environment'] not in ENV or type(z['vlan']) is not int or not 1<=z['vlan']<=4094 or type(z['host_only']) is not bool:raise ValueError('Invalid segment identity')
  key=(z['bridge'],z['vlan'])
  if key in seen:raise ValueError('Duplicate segment')
  seen.add(key);network=ipaddress.IPv4Network(z['subnet'],strict=True)
  if not any(network.subnet_of(p) for p in PRIVATE):raise ValueError('Invalid private subnet')
  gateway=z.get('gateway')
  if z['host_only'] and gateway is not None:raise ValueError('Host-only definitions cannot claim a gateway')
  if gateway is not None and address(gateway) not in network:raise ValueError('Gateway outside subnet')
  assets=z.get('assets',[])
  if not isinstance(assets,list) or len(assets)>64:raise ValueError('Invalid assets')
  for a in assets:
   fields(a,{'id','name','address','environment','role','storage_provisioned','storage_role','layout','configured_link','link_evidence'},{'id','name','address','environment','role'})
   if not re.fullmatch(r'[a-z][a-z0-9-]{0,63}',a['id']) or a['id'] in asset_ids:raise ValueError('Invalid asset identity')
   asset_ids.add(a['id']);text(a['name'],100);text(a['role'])
   if a['environment'] not in ENV or address(a['address']) not in network:raise ValueError('Asset outside configured segment')
   for k in ['storage_role','layout']:
    if k in a:text(a[k])
   if 'storage_provisioned' in a and type(a['storage_provisioned']) is not bool:raise ValueError('Invalid storage flag')
   if 'link_evidence' in a and a['link_evidence']!='caladan-network-current.json':raise ValueError('Unsupported link evidence')
   if 'configured_link' in a:
    link=a['configured_link'];fields(link,{'mode','member_count','member_rate_mbps'},{'mode','member_count','member_rate_mbps'})
    if link['mode'] not in ['802.3ad','active-backup'] or type(link['member_count']) is not int or not 1<=link['member_count']<=8 or type(link['member_rate_mbps']) is not int or link['member_rate_mbps'] not in [10,100,1000,2500,10000,25000]:raise ValueError('Invalid configured link')
 fields(value['capture_feed'],{'bridge','name','guest_ip'},{'bridge','name','guest_ip'});bridge(value['capture_feed']['bridge']);text(value['capture_feed']['name'])
 if value['capture_feed']['guest_ip'] is not None:raise ValueError('Passive capture feed must not claim a guest address')
 return value
