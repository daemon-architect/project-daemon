import pathlib,json,hashlib,unittest
ROOT=pathlib.Path(__file__).parent
class SourceManifestContract(unittest.TestCase):
 def test_exact_complete_source_tree(self):
  m=json.loads((ROOT/'SOURCE-MANIFEST.json').read_text())['files'];current={str(p.relative_to(ROOT)) for p in ROOT.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='SOURCE-MANIFEST.json'};self.assertEqual(set(m),current)
  for name,digest in m.items():
   p=ROOT/name;self.assertTrue(p.resolve().is_relative_to(ROOT.resolve()));self.assertFalse(p.is_symlink());self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),digest,name)
if __name__=='__main__':unittest.main()
