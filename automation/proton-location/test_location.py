import unittest
from location import hint,resolve,identity
class Location(unittest.TestCase):
 def test_country_region_and_secure_core(self):
  self.assertEqual(hint('# US-GA#452')['label'],'Georgia, United States')
  self.assertEqual(hint('# US-NY#1')['label'],'New York, United States')
  self.assertEqual(hint('# CH#12')['label'],'Switzerland')
  self.assertEqual(hint('# SE-US#2')['label'],'United States (via Sweden)')
 def test_ambiguous_or_missing_label_is_unknown(self):
  self.assertIsNone(hint('# custom-location'))
  self.assertIsNone(hint('# US-GA#452\n# CH#12'))
 def test_new_peer_selects_new_location_and_never_keeps_old(self):
  a=identity('synthetic-one','endpoint-one');b=identity('synthetic-two','endpoint-two')
  records=[{'peer_identity':a,'location':hint('# US-GA#452')},{'peer_identity':b,'location':hint('# CH#12')}]
  self.assertEqual(resolve(a,records)['label'],'Georgia, United States')
  self.assertEqual(resolve(b,records)['label'],'Switzerland')
  self.assertIsNone(resolve(identity('unknown','unknown'),records))
  self.assertIsNone(resolve(None,records))
 def test_conflicting_hints_fail_closed(self):
  a=identity('a','b');self.assertIsNone(resolve(a,[{'peer_identity':a,'location':hint('# CH#1')},{'peer_identity':a,'location':hint('# US-GA#1')}]))
