import unittest
import scenarios
from exercise_api import validate
class Scenarios(unittest.TestCase):
 def test_every_category_has_control_and_abuse(self):
  self.assertEqual(len(scenarios.CATALOG),7)
  for ex,c in scenarios.CATALOG.items():
   with self.subTest(ex=ex):
    bad=scenarios.probe(ex,c['example']['value'],False)
    good=scenarios.probe(ex,c['normal'],False)
    self.assertTrue(scenarios.checks(ex,good,bad)[1])
    fixed=scenarios.probe(ex,c['example']['value'],True)
    normal=scenarios.probe(ex,c['normal'],True)
    self.assertTrue(scenarios.checks(ex,normal,fixed)[0])
 def test_invalid_inputs_and_inventory_boundaries(self):
  for ex in scenarios.CATALOG:
   with self.assertRaises(ValueError):scenarios.probe(ex,'x'*129,True)
   with self.assertRaises(ValueError):scenarios.probe(ex,{},True)
  for q in ['0','-1','999999']:
   self.assertEqual(scenarios.probe('design',q,True)['remaining'],2)
  self.assertEqual(scenarios.probe('design','not-a-number',True)['status'],400)
 def test_cryptographic_fixture_rejects_tampering(self):
  self.assertEqual(scenarios.probe('integrity','original',True)['status'],200)
  self.assertEqual(scenarios.probe('integrity','tampered',True)['status'],422)
  self.assertEqual(scenarios.probe('supply','training-package-v1',True)['status'],200)
  self.assertEqual(scenarios.probe('supply','training-package-v1 ',True)['status'],422)
 def test_api_allows_only_fixed_operations(self):
  for ex in scenarios.CATALOG:validate({'action':'start','exercise':ex})
  for extra in [{'vmid':525},{'command':'id'},{'path':'/etc/passwd'}]:
   with self.assertRaises(ValueError):validate({'action':'start','exercise':'supply',**extra})
  with self.assertRaises(ValueError):validate({'action':'request','run':'a'*32,'operation':'shell','payload':{}})
