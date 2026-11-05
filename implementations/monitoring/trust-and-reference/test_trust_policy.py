import unittest,tempfile,pathlib,os,hashlib
from trust_policy import read,fingerprints,compare_sets,policy_extras,directory,approved_compatibility_link,Review
class TrustPolicyTests(unittest.TestCase):
 def test_private_material_refused(self):
  with self.assertRaises(Review):fingerprints(b'PRIVATE KEY')
 def test_arbitrary_text_refused(self):
  with self.assertRaises(Review):fingerprints(b'not a certificate')
 def test_added_certificate_is_not_a_clean_comparison(self):self.assertEqual(compare_sets({'old'},{'old','injected'})['unexpected'],1)
 def test_missing_certificate_is_not_a_clean_comparison(self):self.assertEqual(compare_sets({'needed'},set())['missing'],1)
 def test_symlink_cannot_be_read_as_regular_input(self):
  with tempfile.TemporaryDirectory() as td:
   root=pathlib.Path(td);f=root/'actual';f.write_text('public metadata');link=root/'link';link.symlink_to(f)
   with self.assertRaises(OSError):read(link,1000,uid=os.getuid())
 def test_writable_input_refused(self):
  with tempfile.TemporaryDirectory() as td:
   p=pathlib.Path(td)/'metadata';p.write_text('data');p.chmod(0o666)
   with self.assertRaises(Review):read(p,1000,uid=os.getuid())
 def test_unapproved_nonanchor_policy_detected(self):
  with tempfile.TemporaryDirectory() as td:
   root=pathlib.Path(td);(root/'injected.p11-kit').write_text('fixture');self.assertEqual(policy_extras(root,set()),1)
 def test_unapproved_directory_symlink_detected(self):
  with tempfile.TemporaryDirectory() as td:
   root=pathlib.Path(td)/'policy';root.mkdir();other=pathlib.Path(td)/'outside';other.mkdir();(root/'injected').symlink_to(other,target_is_directory=True);self.assertEqual(policy_extras(root,set()),1)
 def test_verified_policy_file_is_allowed(self):
  with tempfile.TemporaryDirectory() as td:
   root=pathlib.Path(td);p=root/'README';p.write_text('fixture');self.assertEqual(policy_extras(root,{str(p)}),0)
 def test_export_hash_link_cannot_escape(self):
  with tempfile.TemporaryDirectory() as td:
   root=pathlib.Path(td)/'export';root.mkdir();other=pathlib.Path(td)/'outside.pem';other.write_text('public fixture');(root/'12345678.0').symlink_to(other)
   with self.assertRaises(Review):directory(root)
 def test_generated_compat_link_needs_verified_vendor_target(self):
  with tempfile.TemporaryDirectory() as td:
   root=pathlib.Path(td);target=root/'vendor';target.write_text('public fixture');link=root/'compat';link.symlink_to(target)
   self.assertFalse(approved_compatibility_link(link,{str(target)},set(),uid=os.getuid()))
   self.assertTrue(approved_compatibility_link(link,{str(target)},{str(target)},uid=os.getuid()))
 def test_unapproved_compat_link_target_is_rejected(self):
  with tempfile.TemporaryDirectory() as td:
   root=pathlib.Path(td);target=root/'unapproved';target.write_text('public fixture');link=root/'compat';link.symlink_to(target)
   self.assertFalse(approved_compatibility_link(link,set(),{str(target)},uid=os.getuid()))
if __name__=='__main__':unittest.main()
