import unittest
from hold_release_policy import require_release,LEGACY_REASON,REQUIRED
class Gate(unittest.TestCase):
 def setUp(self):self.g={k:True for k in REQUIRED}
 def test_all_current_dependencies(self):self.assertTrue(require_release(LEGACY_REASON,True,self.g))
 def test_foreign_manual_hold_is_preserved(self):
  with self.assertRaises(ValueError):require_release('Operator maintenance',True,self.g)
 def test_missing_gate_is_not_assumed(self):
  self.g.pop('core_recovery_verified')
  with self.assertRaises(ValueError):require_release(LEGACY_REASON,True,self.g)
 def test_numeric_true_is_not_proof(self):
  self.g['media_backups_verified']=1
  with self.assertRaises(ValueError):require_release(LEGACY_REASON,True,self.g)
 def test_any_failed_dependency_holds(self):
  for key in REQUIRED:
   g=dict(self.g);g[key]=False
   with self.assertRaises(ValueError):require_release(LEGACY_REASON,True,g)
 def test_unknown_dependency_schema_holds(self):
  self.g['guessed_gate']=True
  with self.assertRaises(ValueError):require_release(LEGACY_REASON,True,self.g)
 def test_already_unheld_cannot_be_rewritten(self):
  with self.assertRaises(ValueError):require_release(LEGACY_REASON,False,self.g)
if __name__=='__main__':unittest.main()
