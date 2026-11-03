import unittest,pathlib,json,hashlib,runpy
HERE=pathlib.Path(__file__).resolve().parent
class Source(unittest.TestCase):
 def test_all_reviewed_sources_and_live_installer_pin_match(self):
  m=json.loads((HERE/'SOURCE-MANIFEST.json').read_text())
  for name,value in m['source_files'].items():self.assertEqual(hashlib.sha256((HERE/name).read_bytes()).hexdigest(),value,name)
  self.assertEqual(runpy.run_path(str(HERE/'install.py'))['AFTER'],m['source_files']['certificate_reloader.py'])
  v=json.loads((HERE/'verification-20261103.json').read_text());self.assertEqual(v['repair_acceptance']['native']['source_sha256'],m['source_files']['certificate_reloader.py'])
if __name__=='__main__':unittest.main()
