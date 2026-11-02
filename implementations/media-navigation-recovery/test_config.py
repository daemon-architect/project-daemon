import unittest
from unittest.mock import patch
import install as x
class ConfigurationGuards(unittest.TestCase):
 def sample(self):return "server {\n  # protected policy\n  location ^~ /requests {\n   set $app 'requests';\n   proxy_pass http://daemon_seerr;\n"+x.ANCHOR+"\n  }\n}\n"
 def test_changes_are_only_the_two_declared_insertions(self):
  before=self.sample();after=x.patch_config(before);self.assertEqual(after.replace(x.REFERENCE,'',1).replace('\n'+x.FILTERS.rstrip('\n'),'',1),before);self.assertEqual(after.count(x.REFERENCE),1);self.assertIn('"/$app/sw.js"',after)
 def test_unknown_duplicate_or_already_modified_layout_is_refused(self):
  sample=self.sample()
  for bad in [sample.replace('daemon_seerr','unknown'),sample+sample,x.patch_config(sample),sample.replace(x.ANCHOR,'')]:
   with self.assertRaises(ValueError):x.patch_config(bad)
 def test_nonroot_stops_before_filesystem_access(self):
  with patch.object(x.os,'geteuid',return_value=1000),patch.object(x.CONFIG.__class__,'lstat') as read:
   with self.assertRaises(PermissionError):x.apply({},'unused')
   read.assert_not_called()
 def test_unrecognized_assets_stop_before_filesystem_access(self):
  with patch.object(x.os,'geteuid',return_value=0),patch.object(x.CONFIG.__class__,'lstat') as read:
   with self.assertRaisesRegex(ValueError,'asset'):x.apply({'other':'value'},'unused')
   read.assert_not_called()
if __name__=='__main__':unittest.main()
