import unittest
from guard import allowed
from plex_update import version
class Policy(unittest.TestCase):
 def test_valid(self):self.assertTrue(allowed({'allowed':True,'machine_id':'a','issued_at':100,'expires_at':200},'a',150))
 def test_invalid(self):
  p={'allowed':True,'machine_id':'a','issued_at':100,'expires_at':200}
  for changed in [{'allowed':False},{'machine_id':'b'},{'issued_at':160},{'expires_at':149},{'expires_at':99999}]:self.assertFalse(allowed(p|changed,'a',150))
 def test_missing(self):self.assertFalse(allowed({},'a',150))
 def test_stale(self):self.assertFalse(allowed({'allowed':True,'machine_id':'a','issued_at':1,'expires_at':5000},'a',2000))
 def test_versions(self):self.assertGreater(version('1.43.4.10903-e5521bd8c'),version('1.43.3.10861-abcdef'))
 def test_invalid_version(self):
  for v in ['latest','1.43.5-beta','1.43.5;reboot','../path']:
   with self.assertRaises(ValueError):version(v)
if __name__=='__main__':unittest.main()

from coordinator import recovery_ok
class Recovery(unittest.TestCase):
 def test_requires_exact_fresh_set(self):
  p={'state':'verified','source_set':'a','latest_set':'a','verified_vmids':[500,501,521,522,523,525,540],'source_completed_at':100}
  self.assertTrue(recovery_ok(p,200))
  for c in [{'state':'failed'},{'latest_set':'b'},{'verified_vmids':[500]},{'source_completed_at':-999999}]:self.assertFalse(recovery_ok(p|c,200))
