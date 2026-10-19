import json,pathlib,tempfile,unittest
from release_manifest import collect
ROOT=pathlib.Path(__file__).resolve().parents[2]
class ReleaseMetadata(unittest.TestCase):
 def test_pointer_and_docs(self):
  base=ROOT/'releases/phoenix';current=json.loads((base/'current.json').read_text());manifest=json.loads((base/current['manifest']).read_text());history=json.loads((base/current['history']).read_text())
  self.assertEqual(current['version'],manifest['version']);self.assertEqual(current['git_tag'],manifest['git_tag']);self.assertEqual(history['releases'][-1]['revision'],current['version'])
  for p in [ROOT/'README.md',ROOT/'automation/phoenix-work-queue/README.md']:self.assertIn('Phoenix '+current['version'],p.read_text())
 def test_no_stale_generator_default(self):
  with tempfile.TemporaryDirectory() as d:
   with self.assertRaises(TypeError):collect(d,d)
   with self.assertRaises(ValueError):collect(d,d,'2026.10.18.1')
   self.assertEqual(collect(d,d,'R47')['git_tag'],'phoenix/R47')
if __name__=='__main__':unittest.main()
