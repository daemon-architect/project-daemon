"""Strict data-only WireGuard profile intake. No hooks, shell, DNS or routes applied."""
import base64,configparser,ipaddress,re
from proton_location import hint,identity

class ProfileValidationError(ValueError):
 """Only fixed, secret-free validation messages may use this type."""

def key(value):
 try:return len(base64.b64decode(value,validate=True))==32
 except (ValueError,TypeError):return False

def parse(text,label):
 if not isinstance(text,str) or not 100<=len(text.encode())<=8192:raise ProfileValidationError('Choose a WireGuard .conf file no larger than 8 KiB.')
 if not isinstance(label,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9 ._#()-]{0,63}',label):raise ProfileValidationError('Use a short server/location label with letters and numbers.')
 p=configparser.ConfigParser(interpolation=None,strict=True);p.optionxform=str
 try:p.read_string(text)
 except configparser.Error:raise ProfileValidationError('Invalid WireGuard configuration.') from None
 if p.defaults() or set(p.sections())!={'Interface','Peer'}:raise ProfileValidationError('Exactly one Interface and one Peer are required.')
 i=dict(p['Interface']);q=dict(p['Peer'])
 if set(i)-{'PrivateKey','Address','DNS','MTU'} or set(q)-{'PublicKey','AllowedIPs','Endpoint','PersistentKeepalive'}:raise ProfileValidationError('Unsupported settings or executable hooks are not accepted.')
 if not key(i.get('PrivateKey')) or not key(q.get('PublicKey')):raise ProfileValidationError('Invalid WireGuard key encoding.')
 try:
  addresses=[ipaddress.ip_interface(x.strip()) for x in i['Address'].split(',')]
 except (KeyError,ValueError):raise ProfileValidationError('Address must contain valid IPv4 or IPv6 interface addresses.') from None
 ipv4=[x for x in addresses if x.version==4];ipv6=[x for x in addresses if x.version==6]
 if len(ipv4)!=1 or len(ipv6)>1:raise ProfileValidationError('This Cerberus deployment requires exactly one IPv4 tunnel address; IPv6-only profiles are not supported.')
 address=ipv4[0]
 if address.network.prefixlen!=32:raise ProfileValidationError('The IPv4 tunnel address must use a /32 prefix.')
 try:
  endpoint,port=q['Endpoint'].rsplit(':',1);ip=ipaddress.ip_address(endpoint.strip('[]'));port=int(port)
 except (KeyError,ValueError):raise ProfileValidationError('Endpoint must be a numeric public IPv4 address followed by a valid port; hostname endpoints are not supported.') from None
 if ip.version!=4 or not ip.is_global or not 1<=port<=65535:raise ProfileValidationError('This Cerberus deployment requires a public IPv4 server endpoint and port 1–65535; IPv6 endpoints are not supported.')
 try:allowed={str(ipaddress.ip_network(x.strip())) for x in q['AllowedIPs'].split(',')}
 except (KeyError,ValueError):raise ProfileValidationError('AllowedIPs must contain valid network prefixes.') from None
 if not allowed<= {'0.0.0.0/0','::/0'} or '0.0.0.0/0' not in allowed:raise ProfileValidationError('Expected a full-tunnel IPv4 provider profile.')
 if 'MTU' in i and (not i['MTU'].isdigit() or not 1280<=int(i['MTU'])<=1500):raise ProfileValidationError('Unsupported MTU.')
 if 'PersistentKeepalive' in q and (not q['PersistentKeepalive'].isdigit() or not 0<=int(q['PersistentKeepalive'])<=120):raise ProfileValidationError('Invalid keepalive.')
 if 'DNS' in i:
  try:
   for value in i['DNS'].split(','):ipaddress.ip_address(value.strip())
  except ValueError:raise ProfileValidationError('DNS must contain address values only.') from None
 return {'label':label,'private_key':i['PrivateKey'],'public_key':q['PublicKey'],'address':str(address),'endpoint':str(ip),'port':port,'metadata':{'label':label,'protocol':'WireGuard','endpoint_validation':'Public IPv4 format only; Proton ownership not yet verified','dns_policy':'Existing Cerberus DNS retained','routing_policy':'Existing IPv4 routing retained; uploaded routes are not applied','status':'staged','peer_identity':identity(q['PublicKey'],str(ip)+':'+str(port)),'location':hint(text)}}
