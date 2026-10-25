import importlib.util,pathlib,time,unittest
from unittest.mock import patch
s=importlib.util.spec_from_file_location('controller',pathlib.Path(__file__).with_name('controller.py'));c=importlib.util.module_from_spec(s);s.loader.exec_module(c)
class RecoveryGates(unittest.TestCase):
 def test_recovery_membership(self):
  d={'state':'verified','verified_vmids':[500],'source_set':'same','latest_set':'same','source_completed_at':time.time()}
  with self.assertRaises(AssertionError):c.validate_recovery(d)
 def test_recovery_replica_mismatch(self):
  d={'state':'verified','verified_vmids':[500,501,521,522,523,525,540],'source_set':'old','latest_set':'new','source_completed_at':time.time()}
  with self.assertRaises(AssertionError):c.validate_recovery(d)
 def test_recovery_current(self):
  c.validate_recovery({'state':'verified','verified_vmids':[500,501,521,522,523,525,540],'source_set':'same','latest_set':'same','source_completed_at':time.time()})
 def receipt(self):return {'success':True,'decryption_verified':True,'archive_integrity_verified':True,'observed_at':time.time(),'backup_file':'forge02-config-20261025T120000Z.cms'}
 def test_failed_backup_stops_before_network(self):
  r=self.receipt();r['success']=False
  with patch.object(c.subprocess,'run') as run:
   with self.assertRaises(AssertionError):c.replicate({'id':'forge02'},r)
   run.assert_not_called()
 def test_old_backup_stops_before_network(self):
  r=self.receipt();r['observed_at']=time.time()-3601
  with patch.object(c.subprocess,'run') as run:
   with self.assertRaises(AssertionError):c.replicate({'id':'forge02'},r)
   run.assert_not_called()
 def test_path_traversal_stops_before_network(self):
  r=self.receipt();r['backup_file']='../private.cms'
  with patch.object(c.subprocess,'run') as run:
   with self.assertRaises(AssertionError):c.replicate({'id':'forge02'},r)
   run.assert_not_called()
if __name__=='__main__':unittest.main()
