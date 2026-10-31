import unittest
from activation_notice import activation_notice
class NoticeTests(unittest.TestCase):
 def test_current_member_has_no_notice(self):self.assertIsNone(activation_notice({'name':'forge','required':False}))
 def test_unknown_required_does_not_invent_cause(self):self.assertIsNone(activation_notice({'name':'forge','required':None}))
 def test_new_kernel_is_named_without_false_marker(self):
  r=activation_notice({'name':'forge','available':True,'required':True,'marker_present':False,'running_kernel_is_newest_installed':False,'running_kernel':'7.0.1-1-pve','newest_installed_kernel':'7.0.1-2-pve'});self.assertIn('newer installed kernel',r);self.assertNotIn('marker',r)
 def test_real_marker_is_named(self):self.assertIn('current reboot marker present',activation_notice({'name':'forge','available':True,'required':True,'marker_present':True}))
 def test_incomplete_evidence_not_claimed_current(self):self.assertIn('incomplete',activation_notice({'name':'forge','available':False,'required':True}))
 def test_malformed_versions_not_echoed(self):
  r=activation_notice({'name':'forge','available':True,'required':True,'running_kernel_is_newest_installed':False,'running_kernel':'unsafe/value','newest_installed_kernel':'other'});self.assertNotIn('unsafe',r);self.assertNotIn('other',r)
 def test_unrecognized_cause_is_explicit(self):self.assertIn('no reboot marker is asserted',activation_notice({'name':'forge','available':True,'required':True}))
if __name__=='__main__':unittest.main()
