import unittest
from hypervisor_backup_view import backup_status
class BackupView(unittest.TestCase):
 def value(self):return {'success':True,'encrypted':True,'decryption_verified':True,'archive_integrity_verified':True,'coverage_schema':'daemon.hypervisor-config-coverage.v2','network_includes_verified':True,'shared_modules_verified':True,'unit_dropin_directories_verified':2}
 def test_complete_coverage_is_verified_but_not_restored(self):
  status,reason=backup_status(self.value(),True);self.assertEqual(status,'verified');self.assertIn('restore has not been tested',reason)
 def test_legacy_integrity_is_not_current_coverage(self):
  v=self.value();v.pop('coverage_schema');self.assertEqual(backup_status(v,True)[0],'unknown')
 def test_old_success_never_overrides_staleness(self):self.assertEqual(backup_status(self.value(),False)[0],'unknown')
 def test_explicit_native_failure_is_reported(self):self.assertEqual(backup_status({**self.value(),'success':False},True)[0],'failed')
 def test_missing_encryption_proof_is_unknown(self):self.assertEqual(backup_status({**self.value(),'encrypted':None},True)[0],'unknown')
 def test_unverified_includes_are_unknown(self):self.assertEqual(backup_status({**self.value(),'network_includes_verified':False},True)[0],'unknown')
 def test_missing_dropin_count_is_unknown(self):
  v=self.value();v.pop('unit_dropin_directories_verified');self.assertEqual(backup_status(v,True)[0],'unknown')
if __name__=='__main__':unittest.main()
