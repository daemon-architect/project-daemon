import hashlib,json,pathlib,unittest
HERE=pathlib.Path(__file__).parent
class SourceTests(unittest.TestCase):
 def test_reviewed_files_match_manifest(self):
  m=json.loads((HERE/'SOURCE-MANIFEST.json').read_text())
  for n,h in m['files'].items():self.assertEqual(hashlib.sha256((HERE/n).read_bytes()).hexdigest(),h,n)
 def test_complete_probe_and_worker_runtime_pins(self):
  m=json.loads((HERE/'SOURCE-MANIFEST.json').read_text());self.assertEqual(hashlib.sha256((HERE/'automation_probe.py').read_bytes()).hexdigest(),m['runtime']['probe']);self.assertEqual(hashlib.sha256((HERE/'integrity_triage.py').read_bytes()).hexdigest(),m['runtime']['triage'])
 def test_dropins_match_installer(self):
  import runpy
  n=runpy.run_path(str(HERE/'install.py'),run_name='test_installer_constants');self.assertEqual((HERE/'units/40-dependency-recovery.service.conf').read_text(),n['SERVICE']);self.assertEqual((HERE/'units/40-dependency-recovery.timer.conf').read_text(),n['TIMER'])
if __name__=='__main__':unittest.main()
