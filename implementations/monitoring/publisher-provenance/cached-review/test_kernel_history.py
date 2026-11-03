import unittest
from kernel_history import correlate
class History(unittest.TestCase):
 def setUp(self):self.p='/boot/vmlinuz-6.12.0-211.16.1.el10_2.x86_64';self.r={'name':'kernel-core','version':'6.12.0','release':'211.16.1.el10_2','arch':'x86_64','action_name':'REMOVE','transaction_state':1,'item_state':1}
 def test_completed_remove_attributes_vmlinuz_initramfs_kdump_and_hmac(self):
  paths=[self.p,'/boot/loader/entries/example-6.12.0-211.16.1.el10_2.x86_64.conf','/boot/initramfs-6.12.0-211.16.1.el10_2.x86_64.img','/boot/initramfs-6.12.0-211.16.1.el10_2.x86_64kdump.img','/boot/.vmlinuz-6.12.0-211.16.1.el10_2.x86_64.hmac'];v=correlate(paths,[self.r]);self.assertEqual(v['matching_completed_kernel_removals'],5);self.assertFalse(v['baseline_accepted'])
 def test_failed_or_incomplete_transaction_cannot_attribute(self):
  for key in ['transaction_state','item_state']:
   r=dict(self.r);r[key]=0;self.assertEqual(correlate([self.p],[r])['matching_completed_kernel_removals'],0)
 def test_boolean_success_is_not_native_state(self):
  r=dict(self.r);r['item_state']=True;self.assertEqual(correlate([self.p],[r])['matching_completed_kernel_removals'],0)
 def test_install_upgrade_and_unknown_action_do_not_authorize_removal(self):
  for action in ['INSTALL','UPGRADE','unknown']:
   r=dict(self.r);r['action_name']=action;self.assertEqual(correlate([self.p],[r])['matching_completed_kernel_removals'],0)
 def test_other_kernel_identity_cannot_attribute(self):
  r=dict(self.r);r['release']='211.17.1.el10_2';self.assertEqual(correlate([self.p],[r])['matching_completed_kernel_removals'],0)
 def test_unknown_suffix_and_path_are_not_accepted(self):
  self.assertEqual(correlate([self.p+'.other'],[self.r])['matching_completed_kernel_removals'],0)
  for p in ['/etc/passwd','/boot/../etc/passwd']:
   with self.assertRaises(ValueError):correlate([p],[self.r])
 def test_unattributed_path_remains_visible(self):self.assertEqual(correlate([self.p],[])['unattributed_boot_paths'],1)
if __name__=='__main__':unittest.main()
