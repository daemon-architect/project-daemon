import hashlib,json,pathlib,runpy,unittest
HERE=pathlib.Path(__file__).parent
class Source(unittest.TestCase):
 def test_actual_sources_and_native_consumers(self):
  m=json.loads((HERE/'SOURCE-MANIFEST.json').read_text())
  for n,h in m['source_files'].items():self.assertEqual(hashlib.sha256((HERE/n).read_bytes()).hexdigest(),h,n)
  self.assertEqual(runpy.run_path(str(HERE/'install_configuration.py'))['AFTER'],m['source_files']['integrity_triage.py']);self.assertEqual(hashlib.sha256((HERE.parent/'publisher-provenance/source/automation_probe.py').read_bytes()).hexdigest(),m['native_collector_sha256'])
if __name__=='__main__':unittest.main()
