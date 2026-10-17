import unittest,base64
from profile import parse
KEY=base64.b64encode(bytes(range(32))).decode()
CONF='[Interface]\nPrivateKey = '+KEY+'\nAddress = 10.2.0.2/32\nDNS = 10.2.0.1\n[Peer]\nPublicKey = '+KEY+'\nAllowedIPs = 0.0.0.0/0, ::/0\nEndpoint = 8.8.8.8:51820\n'
class Profile(unittest.TestCase):
 def test_metadata_contains_no_secrets_or_addresses(self):
  v=parse(CONF,'US location test');self.assertNotIn(KEY,str(v['metadata']));self.assertNotIn('8.8.8.8',str(v['metadata']))
 def test_dual_stack_uses_ipv4_only(self):
  v=parse(CONF.replace('Address = 10.2.0.2/32','Address = 10.2.0.2/32, fd00::2/128'),'US - Miami #85')
  self.assertEqual(v['address'],'10.2.0.2/32');self.assertNotIn('fd00',str(v))
 def test_ipv6_only_and_multiple_addresses_rejected(self):
  for address in ['fd00::2/128','10.2.0.2/32, 10.2.0.3/32','10.2.0.2/32, fd00::2/128, fd00::3/128']:
   with self.assertRaisesRegex(ValueError,'exactly one IPv4'):parse(CONF.replace('10.2.0.2/32',address),'Test')
 def test_ipv6_endpoint_rejected_explicitly(self):
  with self.assertRaisesRegex(ValueError,'IPv6 endpoints'):parse(CONF.replace('8.8.8.8:51820','[2001:db8::1]:51820'),'Test')
 def test_reject_hooks_and_extra_peers(self):
  for s in [CONF.replace('[Peer]','PostUp = id\n[Peer]'),CONF+'\n[Peer]\n',CONF.replace('[Peer]','Table = auto\n[Peer]')]:
   with self.assertRaises(ValueError):parse(s,'Test')
 def test_reject_private_endpoint_and_missing_default(self):
  for s in [CONF.replace('8.8.8.8','127.0.0.1'),CONF.replace('0.0.0.0/0, ::/0','192.168.0.0/16'),CONF.replace(KEY,'bad')]:
   with self.assertRaises(ValueError):parse(s,'Test')
 def test_reject_oversize_and_labels(self):
  with self.assertRaises(ValueError):parse(CONF+'#'*9000,'Test')
  with self.assertRaises(ValueError):parse(CONF,'<script>')
if __name__=='__main__':unittest.main()
