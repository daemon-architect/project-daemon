import hashlib,json,pathlib,runpy,unittest
HERE=pathlib.Path(__file__).parent
class Sources(unittest.TestCase):
 def test_actual_source_pins_and_manifest(self):
  m=json.loads((HERE/'SOURCE-MANIFEST.json').read_text())
  for n,h in m['source_files'].items():self.assertEqual(hashlib.sha256((HERE/n).read_bytes()).hexdigest(),h,n)
  ns=runpy.run_path(str(HERE/'install_context.py'));self.assertEqual(ns['INSTALLED'],m['source_files']['integrity_triage.py']);p=runpy.run_path(str(HERE/'provenance_context.py'));self.assertEqual(p['REFERENCE_SHA256'],m['source_files']['ca-retirement-reference.json'])
if __name__=='__main__':unittest.main()
