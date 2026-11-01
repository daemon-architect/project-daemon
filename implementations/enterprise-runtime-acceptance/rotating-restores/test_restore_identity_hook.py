import importlib.util,pathlib,sys,tempfile,unittest
from unittest.mock import patch
B=pathlib.Path(__file__).parent;sys.path.insert(0,str(B));s=importlib.util.spec_from_file_location('native_restore',B/'enterprise_restore.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
import controller_identity_recovery as h
class RestoreHook(unittest.TestCase):
 def report(self):return {'run_id':'owned-test','profile':'ctrl','source_vmid':523,'test_name':'VERIFY-CTRL','started_at':100,'deadline':200,'backup_created_at':90,'network_disconnected':True,'onboot_disabled':True,'checks':[]}
 def cfg(self):return {'test_vmid':9910,'restore_storage':'local-lvm'}
 def config(self):return {'name':'VERIFY-CTRL','description':'enterprise-restore-assurance:owned-test','onboot':0,'scsi0':'local-lvm:vm-9910-disk-0'}
 def test_other_profiles_do_not_read_or_inspect_identity(self):
  with patch.object(m,'cmd') as command,patch.object(m,'get') as get:
   self.assertIsNone(m.controller_reference({'id':'log'}));self.assertIsNone(m.verify_controller_identity({}, {}, {'id':'log'},None));command.assert_not_called();get.assert_not_called()
 def test_configured_source_failure_refuses_before_restore(self):
  with patch.object(h,'current_reference',side_effect=h.IdentityRefused('No reference')):
   with self.assertRaises(m.Refused):m.controller_reference({'id':'ctrl','source_vmid':523})
 def test_ownership_change_refuses_before_guest_execution(self):
  with patch.object(m,'get',return_value={**self.config(),'net0':'virtio'}),patch.object(m,'inspect_guest') as inspect:
   with self.assertRaises(m.Refused):m.verify_controller_identity(self.cfg(),self.report(),{'id':'ctrl'},'0'*64)
   inspect.assert_not_called()
 def test_pass_is_persisted_and_part_of_native_acceptance(self):
  report=self.report();data={**{k:True for k in h.CHECKS},'key_material_returned':False}
  with tempfile.TemporaryDirectory() as d,patch.object(m,'ROOT',pathlib.Path(d)),patch.object(m,'get',return_value=self.config()),patch.object(m,'inspect_guest',return_value=data),patch.object(m.time,'time',return_value=150):
   m.verify_controller_identity(self.cfg(),report,{'id':'ctrl'},'0'*64);self.assertTrue(report['checks'][-1]['passed']);self.assertTrue((pathlib.Path(d)/'inventory-identity-recovery-current.json').is_file())
 def test_failed_identity_never_reaches_native_verified(self):
  report=self.report();data={**{k:True for k in h.CHECKS},'key_material_returned':False};data['public_identity_matches_current']=False
  with tempfile.TemporaryDirectory() as d,patch.object(m,'ROOT',pathlib.Path(d)),patch.object(m,'get',return_value=self.config()),patch.object(m,'inspect_guest',return_value=data),patch.object(m.time,'time',return_value=150):
   with self.assertRaises(m.Refused):m.verify_controller_identity(self.cfg(),report,{'id':'ctrl'},'0'*64)
   self.assertFalse(report['checks'][-1]['passed'])
if __name__=='__main__':unittest.main()
