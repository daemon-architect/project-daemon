import copy,unittest
import daemon_system_ownership as m
class Ownership(unittest.TestCase):
 def sample(self):return {'native_sbin':{'file.recurse':[{'name':'/usr/sbin'},{'source':'salt://common/tools/sbin'},{'user':939},{'group':939},{'file_mode':755},{'show_changes':False},{'require':[{'file':'existing'}]}]}}
 def args(self,r):return {k:v for d in r['native_sbin']['file.recurse'] if isinstance(d,dict) for k,v in d.items()}
 def test_exact_tree_root_owned(self):
  x=self.args(m.render(self.sample()));self.assertEqual((x['user'],x['group']),('root','root'))
 def test_immutable_input(self):
  x=self.sample();before=copy.deepcopy(x);m.render(x);self.assertEqual(x,before)
 def test_idempotent(self):
  x=m.render(self.sample());self.assertEqual(m.render(x),x)
 def test_source_mode_requisites_and_diff_policy_preserved(self):
  x=self.args(m.render(self.sample()));self.assertEqual(x['source'],'salt://common/tools/sbin');self.assertEqual(x['file_mode'],755);self.assertFalse(x['show_changes']);self.assertEqual(x['require'],[{'file':'existing'}]);self.assertNotIn('dir_mode',x)
 def test_other_tree_unchanged(self):
  x=self.sample();x['native_sbin']['file.recurse'][0]['name']='/opt/so/conf';self.assertEqual(m.render(x),x)
 def test_prefix_neighbour_unchanged(self):
  x=self.sample();x['native_sbin']['file.recurse'][0]['name']='/usr/sbin-backup';self.assertEqual(m.render(x),x)
 def test_trailing_slash(self):
  x=self.sample();x['native_sbin']['file.recurse'][0]['name']='/usr/sbin/';self.assertEqual(self.args(m.render(x))['user'],'root')
 def test_other_state_type_unchanged(self):
  x={'dir':{'file.directory':[{'name':'/opt/so'},{'user':939}]}};self.assertEqual(m.render(x),x)
 def test_commands_and_pillar_like_data_unchanged(self):
  x={'cmd':{'cmd.run':[{'name':'example-command'}]},'base':{'*':['common']},'role':'standalone'};self.assertEqual(m.render(x),x)
 def test_short_syntax(self):
  x={'/usr/sbin':{'file':['recurse',{'user':939},{'group':939},{'source':'salt://example'}]}};out=m.render(x);self.assertIn({'user':'root'},out['/usr/sbin']['file']);self.assertIn('recurse',out['/usr/sbin']['file'])
 def test_combined_keyword_dict_does_not_lose_other_fields(self):
  x={'native_sbin':{'file.recurse':[{'name':'/usr/sbin','user':939,'source':'salt://example','group':939}]}};self.assertEqual(self.args(m.render(x))['source'],'salt://example')
 def test_duplicate_owner_fields_are_replaced(self):
  x=self.sample();x['native_sbin']['file.recurse'].append({'user':'another'});out=m.render(x);self.assertEqual(sum('user' in d for d in out['native_sbin']['file.recurse'] if isinstance(d,dict)),1)
 def test_multi_target_needs_review(self):
  x={'x':{'file.recurse':[{'names':['/usr/sbin','/other']},{'user':939}]}}
  with self.assertRaises(ValueError):m.render(x)
 def test_non_mapping_passthrough(self):self.assertEqual(m.render(['ordinary','data']),['ordinary','data'])
 def test_individual_admin_helper_root_owned(self):
  x={'helper':{'file.managed':[{'name':'/usr/sbin/so-example'},{'user':947},{'group':939},{'mode':755}]}};r=m.render(x)['helper']['file.managed'];self.assertIn({'user':'root'},r);self.assertIn({'mode':755},r)
 def test_admin_directory_root_owned(self):
  x={'dir':{'file.directory':[{'name':'/usr/sbin'},{'user':939},{'dir_mode':555}]}};r=m.render(x)['dir']['file.directory'];self.assertIn({'user':'root'},r);self.assertIn({'dir_mode':555},r)
 def test_traversal_outside_admin_tree_unchanged(self):
  x={'x':{'file.managed':[{'name':'/usr/sbin/../example'},{'user':939}]}};self.assertEqual(m.render(x),x)
 def test_homogeneous_named_admin_files(self):
  x={'x':{'file.managed':[{'names':['/usr/sbin/one','/usr/sbin/two']},{'user':939}]}};self.assertIn({'user':'root'},m.render(x)['x']['file.managed'])
 def test_named_overrides_need_review(self):
  x={'x':{'file.managed':[{'names':[{'/usr/sbin/one':[{'user':939}]}]}]}}
  with self.assertRaises(ValueError):m.render(x)
 def test_scalar_non_state_data_preserved(self):
  x={'ordinary':{'file.managed':'data'}};self.assertEqual(m.render(x),x)
 def test_non_string_data_keys_preserved(self):
  x={'ordinary':{80:{'name':'data'},None:'value'}};self.assertEqual(m.render(x),x)
if __name__=='__main__':unittest.main()
