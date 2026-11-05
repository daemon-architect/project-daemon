import unittest,tempfile,pathlib,json,base64,gzip
import observer_transport as o
class TransportTests(unittest.TestCase):
 def p(self):return {'name':'WAZUH','address':'192.168.80.24','identity_file':'/protected/key','known_hosts':'/protected/hosts'}
 def test_fixed_command(self):
  a=o.command(self.p());self.assertEqual(a[-1],o.TOKEN);self.assertIn('StrictHostKeyChecking=yes',a);self.assertIn('IdentitiesOnly=yes',a)
 def test_public_target_rejected(self):
  v=self.p();v['address']='8.8.8.8'
  with self.assertRaises(ValueError):o.command(v)
 def test_extra_fields_rejected(self):
  v=self.p();v['command']='true'
  with self.assertRaises(ValueError):o.command(v)
 def test_unregistered_role_rejected(self):
  v=self.p();v['name']='sandbox'
  with self.assertRaises(ValueError):o.command(v)
 def test_profile_absence_preserves_expected_hosts(self):
  self.assertEqual([r['name'] for r in o.targets('/not/a/file')],list(o.NAMES));self.assertTrue(all(r['profile_unavailable'] for r in o.targets('/not/a/file')))
 def test_valid_capture(self):
  d={'schema':'daemon.package-metadata.v1','available':True,'observed_at':100,'running_kernel':'6.12.0-test','files':{'var/lib/dpkg/status':''}};self.assertEqual(o.validate_capture(d,101),d)
 def test_stale_capture_rejected(self):
  with self.assertRaises(ValueError):o.validate_capture({'schema':'daemon.package-metadata.v1','available':True,'observed_at':100},221)
 def test_unexpected_path_rejected(self):
  with self.assertRaises(ValueError):o.decode({'etc/shadow':''})
 def test_roundtrip(self):self.assertEqual(o.decode({'etc/os-release':base64.b64encode(gzip.compress(b'example')).decode()}),{'etc/os-release':b'example'})
 def test_expansion_bound(self):
  previous=o.MAX_RAW;o.MAX_RAW=10
  try:
   with self.assertRaises(ValueError):o.decode({'etc/os-release':base64.b64encode(gzip.compress(b'A'*11)).decode()})
  finally:o.MAX_RAW=previous
 def test_combined_expansion_bound(self):
  previous=o.MAX_RAW;o.MAX_RAW=10
  try:
   with self.assertRaises(ValueError):o.decode({n:base64.b64encode(gzip.compress(b'A'*6)).decode() for n in ['etc/os-release','etc/debian_version']})
  finally:o.MAX_RAW=previous
 def test_bad_encoding_rejected(self):
  with self.assertRaises(ValueError):o.decode({'etc/os-release':'bad!!!'})
if __name__=='__main__':unittest.main()
