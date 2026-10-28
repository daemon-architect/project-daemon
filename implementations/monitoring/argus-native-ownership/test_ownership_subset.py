import unittest
from ownership_subset import build_high,metadata_only,validate_results
class Subset(unittest.TestCase):
 def item(self):return {'state':'file','fun':'recurse','name':'/usr/sbin','source':'salt://common/tools/sbin','user':'root','group':'root','file_mode':755,'require':[{'file':'already_provisioned'}],'__id__':'common_sbin','__sls__':'common'}
 def test_only_native_file_recurse_selected(self):
  high,proof=build_high([{'state':'cmd','fun':'run','name':'never-execute'},self.item()]);self.assertEqual(len(high),1);args=[d for d in next(iter(high.values()))['file']];self.assertFalse(any('require' in x for x in args));self.assertIn({'file_mode':755},args)
 def test_missing_policy_rejected(self):
  with self.assertRaises(ValueError):build_high([{**self.item(),'user':939}])
 def test_clean_and_command_gates_rejected(self):
  for key in ['clean','onlyif','unless','check_cmd','force_symlinks']:
   with self.assertRaises(ValueError):build_high([{**self.item(),key:True}])
 def test_external_sources_rejected(self):
  with self.assertRaises(ValueError):build_high([{**self.item(),'source':'https://invalid.example/source'}])
 def test_only_ownership_changes_accepted(self):self.assertEqual(metadata_only({'/usr/sbin':{'/usr/sbin/test':{'user':0,'group':0}}}),{'/usr/sbin','/usr/sbin/test'})
 def test_content_modes_deletion_rejected(self):
  for field in ['diff','mode','new','removed']:
   with self.assertRaises(ValueError):metadata_only({'/usr/sbin/test':{field:'unexpected'}})
 def test_outside_tree_rejected(self):
  with self.assertRaises(ValueError):metadata_only({'/etc/example':{'user':0}})
 def test_apply_requires_all_true_and_full_count(self):
  r={'file_|-daemon_ownership__common_sbin_|-/usr/sbin_|-recurse':{'name':'/usr/sbin','result':None,'changes':{}}};validate_results(r,1)
  with self.assertRaises(ValueError):validate_results(r,1,True)
  with self.assertRaises(ValueError):validate_results(r,2)
 def test_diff_suppression_is_not_duplicated(self):
  high,_=build_high([{**self.item(),'show_changes':True}]);args=next(iter(high.values()))['file'];self.assertEqual([x['show_changes'] for x in args if 'show_changes' in x],[False])
 def test_non_root_ownership_change_rejected(self):
  with self.assertRaises(ValueError):metadata_only({'/usr/sbin/test':{'user':939}})
 def test_individual_admin_file_included(self):
  item={**self.item(),'fun':'managed','name':'/usr/sbin/so-example','source':'salt://example/so-example.py'};high,_=build_high([item]);self.assertEqual(next(iter(high.values()))['file'][0],'managed')
 def test_native_directory_included_without_source(self):
  item={**self.item(),'fun':'directory'};item.pop('source');high,_=build_high([item]);self.assertEqual(next(iter(high.values()))['file'][0],'directory')
 def test_source_traversal_rejected(self):
  with self.assertRaises(ValueError):build_high([{**self.item(),'source':'salt://../outside'}])
if __name__=='__main__':unittest.main()
