"""Validate the explicit functional scope and derive its native egress boundary."""
import ipaddress,pathlib,re,urllib.parse
from functional_transport import private_address,validate_config

RECEIPTS={'delivery':'/opt/daemon/state/phoenix/coverage-remediation-current.json','wazuh':'/opt/daemon/state/phoenix/infrastructure-security-current.json'}

def validate(configuration,transport,resolvers):
 validate_config(transport)
 if set(configuration)!={'root_ca','dns','https','delivery_hosts','wazuh_agent_names','receipts','media_targets'} or configuration['receipts']!=RECEIPTS:raise ValueError('Functional configuration fields or source paths differ')
 if not isinstance(configuration['root_ca'],str) or not pathlib.Path(configuration['root_ca']).is_absolute():raise ValueError('Explicit trust-root path required')
 for name in ['dns','https','delivery_hosts','wazuh_agent_names','media_targets']:
  if not isinstance(configuration[name],list) or not configuration[name]:raise ValueError('Functional check scope is empty')
 if configuration['media_targets']!=[{k:t[k] for k in ['name','role']} for t in transport['targets']]:raise ValueError('Functional roles differ from pinned transport')
 peers={private_address(t['address']) for t in transport['targets']};names={};ids=set()
 for row in configuration['dns']:
  if set(row)!={'id','name','hostname','expected_ipv4'} or not re.fullmatch(r'[a-z0-9-]{1,80}',row['id']) or row['id'] in ids or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9.-]{0,252}',row['hostname']) or row['hostname'] in names or not row['expected_ipv4']:raise ValueError('Invalid or duplicate DNS scope')
  addresses={private_address(x) for x in row['expected_ipv4']};names[row['hostname'].lower()]=addresses;ids.add(row['id']);peers.update(addresses)
 ids=set()
 for row in configuration['https']:
  if not set(row)<={'id','name','url','accepted_status','json_field','json_type','json_value','max_body_bytes','body_contains','body_excludes'} or not {'id','name','url'}<=set(row) or row['id'] in ids:raise ValueError('Invalid or duplicate HTTPS scope')
  url=urllib.parse.urlsplit(row['url'])
  if url.scheme!='https' or not url.hostname or url.username or url.password or url.query or url.fragment or url.hostname.lower() not in names:raise ValueError('HTTPS host must match explicit DNS identity; credentials and query values are forbidden')
  if not all(type(v) is int and 200<=v<400 for v in row.get('accepted_status',[200])) or not row.get('accepted_status',[200]):raise ValueError('Invalid accepted HTTPS statuses')
  if row.get('json_type') not in [None,'boolean']:raise ValueError('Unsupported HTTPS response type')
  limit=row.get('max_body_bytes',65536)
  if type(limit) is not int or not 1<=limit<=1048576:raise ValueError('Invalid response-size bound')
  for field in ['body_contains','body_excludes']:
   markers=row.get(field,[])
   if not isinstance(markers,list) or len(markers)>8 or any(not isinstance(x,str) or not 0<len(x)<=256 for x in markers):raise ValueError('Invalid page markers')
  peers.update(names[url.hostname.lower()]);ids.add(row['id'])
 if not resolvers:raise ValueError('Explicit private DNS resolver required')
 peers.update(private_address(x) for x in resolvers)
 for kind in ['delivery_hosts','wazuh_agent_names']:
  if len(set(configuration[kind]))!=len(configuration[kind]) or any(not isinstance(n,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,79}',n) for n in configuration[kind]):raise ValueError('Invalid or duplicate security source identity')
 return sorted(peers,key=ipaddress.ip_address)

def dropin(peers):
 return '[Service]\nIPAddressAllow=\nIPAddressDeny=\nIPAddressDeny=any\n'+''.join('IPAddressAllow='+private_address(p)+'/32\n' for p in peers)
