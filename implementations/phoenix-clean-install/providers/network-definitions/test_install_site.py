import hashlib,json,pathlib,tempfile,unittest
from install_site import install
class InstallSite(unittest.TestCase):
 def fixture(self):
  t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);root=pathlib.Path(t.name);return root,root/'network-topology.json',json.loads(pathlib.Path(__file__).with_name('site.example.json').read_text())
 def test_fresh_install_is_static_and_readable(self):
  root,p,v=self.fixture();r=install(v,p,checkpoint_root=root/'backups');self.assertEqual(json.loads(p.read_text()),v);self.assertEqual(p.stat().st_mode&0o777,0o644);self.assertFalse(r['network_changes']);self.assertNotIn('observed_at',json.loads(p.read_text()))
 def test_existing_definition_requires_checksum(self):
  root,p,v=self.fixture();p.write_text('old')
  with self.assertRaises(ValueError):install(v,p,checkpoint_root=root/'backups')
  self.assertEqual(p.read_text(),'old')
 def test_checkpoint_preserves_previous_content(self):
  root,p,v=self.fixture();p.write_text('old');p.chmod(0o640);r=install(v,p,hashlib.sha256(b'old').hexdigest(),root/'backups');self.assertEqual((pathlib.Path(r['checkpoint'])/'before.json').read_text(),'old');self.assertEqual(p.stat().st_mode&0o777,0o640)
 def test_symlink_refused(self):
  root,p,v=self.fixture();other=root/'other';other.write_text('keep');p.symlink_to(other)
  with self.assertRaises(ValueError):install(v,p,checkpoint_root=root/'backups')
  self.assertEqual(other.read_text(),'keep')
if __name__=='__main__':unittest.main()
