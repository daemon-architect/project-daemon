import unittest,base64
from profile import parse
KEY=base64.b64encode(bytes(range(32))).decode()
CONF='[Interface]\nPrivateKey = '+KEY+'\nAddress = 192.0.2.2/32\nDNS = 192.0.2.1\n[Peer]\nPublicKey = '+KEY+'\nAllowedIPs = 0.0.0.0/0, ::/0\nEndpoint = 8.8.8.8:51820\n'
class Profile(unittest.TestCase):
 def test_metadata_contains_no_secrets_or_addresses(self):
  v=parse(CONF,'US location test');self.assertNotIn(KEY,str(v['metadata']));self.assertNotIn('8.8.8.8',str(v['metadata']))
 def test_reject_hooks_and_extra_peers(self):
  for s in [CONF.replace('[Peer]','PostUp = id\n[Peer]'),CONF+'\n[Peer]\n',CONF.replace('[Peer]','Table = auto\n[Peer]')]:
   with self.assertRaises(ValueError):parse(s,'Test')
 def test_reject_private_endpoint_and_missing_default(self):
  for s in [CONF.replace('8.8.8.8','127.0.0.1'),CONF.replace('0.0.0.0/0, ::/0','192.0.2.0/24'),CONF.replace(KEY,'bad')]:
   with self.assertRaises(ValueError):parse(s,'Test')
 def test_reject_oversize_and_labels(self):
  with self.assertRaises(ValueError):parse(CONF+'#'*9000,'Test')
  with self.assertRaises(ValueError):parse(CONF,'<script>')
if __name__=='__main__':unittest.main()
