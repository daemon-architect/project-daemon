"""Validate only the intended configured service endpoints, never a discovery range."""
import ipaddress,urllib.parse

def private_ipv4(value):
 try:ip=ipaddress.ip_address(value)
 except (ValueError,TypeError):raise ValueError('A private IPv4 endpoint is required') from None
 if ip.version!=4 or not any(ip in ipaddress.ip_network(n) for n in ['10.0.0.0/8','172.16.0.0/12','192.168.0.0/16']):raise ValueError('A private IPv4 endpoint is required')
 return str(ip)
def peers(catalog,resolvers):
 rows=catalog.get('services') if isinstance(catalog,dict) else None
 if not isinstance(rows,list) or not 0<len(rows)<=100:raise ValueError('A bounded nonempty catalog is required')
 identities=set();allowed={private_ipv4(x) for x in resolvers}
 if not allowed:raise ValueError('At least one explicit private DNS resolver is required')
 for row in rows:
  if not isinstance(row,dict) or not isinstance(row.get('id'),str) or row['id'] in identities:raise ValueError('Unique service identities required')
  identities.add(row['id']);address=str(row.get('address',''));port=row.get('port')
  if type(port) is not int or not 1<=port<=65535:raise ValueError('Invalid service port')
  if row.get('url'):
   url=urllib.parse.urlsplit(row['url'])
   if url.scheme not in ['http','https'] or not url.hostname or url.username or url.password or url.query or url.fragment:raise ValueError('Use a credential-free HTTP or HTTPS service URL')
  if row.get('environment')=='Sandbox' or row.get('hold') or (row.get('access')=='MON local only' and address in ['127.0.0.1','::1']):continue
  allowed.add(private_ipv4(address))
 return sorted(allowed)
def egress(allowed):
 return '[Service]\nIPAddressAllow=\nIPAddressDeny=\nIPAddressDeny=any\n'+''.join('IPAddressAllow='+private_ipv4(ip)+'/32\n' for ip in sorted(set(allowed)))
