import pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).parent))
from catalog_policy import peers,egress
class ConfiguredBoundaryTests(unittest.TestCase):
 def spec(self,**kw):return {'id':'one','address':'192.168.80.10','port':443,'url':'https://service.example.invalid/',**kw}
 def test_only_explicit_endpoint_and_resolver_are_permitted(self):self.assertEqual(peers({'services':[self.spec()]},['192.168.80.1']),['192.168.80.1','192.168.80.10'])
 def test_isolated_and_held_entries_do_not_gain_egress(self):self.assertEqual(peers({'services':[self.spec(environment='Sandbox')]},['192.168.80.1']),['192.168.80.1'])
 def test_public_addresses_cannot_be_added(self):
  with self.assertRaises(ValueError):peers({'services':[self.spec(address='203.0.113.10')]},['192.168.80.1'])
 def test_credential_bearing_urls_are_refused(self):
  for url in ['https://user:secret@service.example.invalid/','https://service.example.invalid/?apikey=fixture']:
   with self.assertRaises(ValueError):peers({'services':[self.spec(url=url)]},['192.168.80.1'])
 def test_duplicate_identities_are_refused(self):
  with self.assertRaises(ValueError):peers({'services':[self.spec(),self.spec()]},['192.168.80.1'])
 def test_unconfigured_policy_has_no_permitted_peer(self):self.assertEqual(egress([]),'[Service]\nIPAddressAllow=\nIPAddressDeny=\nIPAddressDeny=any\n')
if __name__=='__main__':unittest.main()
