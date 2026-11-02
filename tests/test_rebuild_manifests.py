import hashlib,json,pathlib,tempfile,unittest
import verify_rebuild_manifests as v
class ManifestContracts(unittest.TestCase):
 def fixture(self,root):
  (root/'kit').mkdir();(root/'canonical').mkdir();raw=b'pass\n';(root/'kit/source.py').write_bytes(raw);(root/'canonical/source.py').write_bytes(raw);name='kit/SOURCE-PROVENANCE.json';(root/name).write_text(json.dumps({'files':[{'file':'source.py','canonical':'canonical/source.py','destination':'/usr/local/sbin/fixture','sha256':hashlib.sha256(raw).hexdigest()}]}));return name
 def test_matching_canonical_and_manifest_pass(self):
  with tempfile.TemporaryDirectory() as temp:
   root=pathlib.Path(temp);name=self.fixture(root);self.assertFalse(v.check(root,[name])['errors'])
 def test_changed_source_or_canonical_is_rejected(self):
  for rel in ['kit/source.py','canonical/source.py']:
   with tempfile.TemporaryDirectory() as temp:
    root=pathlib.Path(temp);name=self.fixture(root);(root/rel).write_text('changed');self.assertTrue(v.check(root,[name])['errors'])
 def test_symlink_source_is_rejected(self):
  with tempfile.TemporaryDirectory() as temp:
   root=pathlib.Path(temp);name=self.fixture(root);(root/'kit/source.py').unlink();(root/'kit/source.py').symlink_to(root/'canonical/source.py');self.assertTrue(v.check(root,[name])['errors'])
if __name__=='__main__':unittest.main()
