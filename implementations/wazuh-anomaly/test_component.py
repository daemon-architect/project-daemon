import unittest,tempfile,pathlib,json,ast
import patch_phoenix
class ComponentContracts(unittest.TestCase):
 def test_bundle_preserves_existing_module_and_avoids_new_route(self):
  out=patch_phoenix.transform("const PHOENIX_UI_VERSION='R69.15';\nconst x='a'+healthPanel+wdHTML+'b';",'body{}','<button id="release-open">Version R69.15</button><h2>Phoenix Version R69.15</h2><script src="/next/command.js?v=old"></script>')
  self.assertIn('const anomalyUI=',out['command.js']);self.assertNotIn('export function',out['command.js']);self.assertNotIn('/next/anomaly.js',out['command.js']);self.assertIn('R69.16',out['index.html']);self.assertIn('body{}',out['command.css'])
 def test_duplicate_bundle_is_refused(self):
  with self.assertRaises(AssertionError):patch_phoenix.transform('const anomalyUI=1;','','')
 def test_scope_file_is_intentionally_invalid_until_filled(self):
  from policy import specs
  with self.assertRaises(ValueError):specs(json.loads((pathlib.Path(__file__).parent/'enterprise-scope.example.json').read_text())['agent_ids'])
 def test_higher_release_cannot_be_downgraded(self):
  with self.assertRaises(AssertionError):patch_phoenix.transform("const PHOENIX_UI_VERSION='R70.0';const x='a'+healthPanel+wdHTML+'b';",'','')
if __name__=='__main__':unittest.main()
