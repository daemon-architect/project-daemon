import unittest
from apply_web_contracts import reconcile,canonical_dns,IDS
class WebRegistry(unittest.TestCase):
 def test_preserves_all_other_configuration_and_contracts(self):
  old={'https':[{'id':'existing','url':'fixture'}],'media_targets':[{'name':'fixture','private_reference':'local-only'}],'dns':['unchanged']};c=[{'id':x,'url':'fixture'} for x in sorted(IDS)];new=reconcile(old,c);self.assertEqual(new['https'][0],old['https'][0]);self.assertEqual(new['media_targets'],old['media_targets']);self.assertEqual(new['dns'],old['dns']);self.assertEqual(len(old['https']),1);self.assertEqual(reconcile(new,c),new)
 def test_incomplete_or_duplicate_web_set_is_rejected(self):
  for c in [[],[{'id':'web-plex'}]*6]:
   with self.assertRaises(ValueError):reconcile({'https':[]},c)
 def test_duplicate_existing_contract_is_rejected(self):
  with self.assertRaises(ValueError):reconcile({'https':[{'id':'x'},{'id':'x'}]},[{'id':x} for x in IDS])
class CanonicalPlexDNS(unittest.TestCase):
 def baseline(self):return {'dns':[{'id':'plex','name':'Plex','hostname':'plex-host.example.invalid','expected_ipv4':['192.168.80.31']}],'https':[{'id':'web-plex','url':'https://plex.example.invalid:32400/web/index.html'}],'unrelated':{'preserved':True}}
 def test_only_canonical_monitor_alias_is_added_and_repeat_is_noop(self):
  old=self.baseline();new=canonical_dns(old);self.assertEqual(new['dns'][0],old['dns'][0]);self.assertEqual(new['dns'][1]['expected_ipv4'],old['dns'][0]['expected_ipv4']);self.assertEqual(new['unrelated'],old['unrelated']);self.assertEqual(len(old['dns']),1);self.assertEqual(canonical_dns(new),new)
 def test_existing_canonical_identity_is_preserved(self):
  old=self.baseline();old['dns'][0]['hostname']='plex.example.invalid';self.assertEqual(canonical_dns(old),old)
 def test_alias_collision_and_missing_baseline_stop(self):
  old=self.baseline();old['dns'][0]['id']='plex-web'
  with self.assertRaises(ValueError):canonical_dns(old)
 def test_credentials_or_non_https_cannot_define_alias(self):
  for url in ['http://plex.example.invalid/','https://user:fixture@plex.example.invalid/','https://plex.example.invalid/?token=fixture']:
   old=self.baseline();old['https'][0]['url']=url
   with self.assertRaises(ValueError):canonical_dns(old)
if __name__=='__main__':unittest.main()
