import pathlib,tempfile,unittest
from unittest.mock import patch
import site_bindings as s
class SiteBindings(unittest.TestCase):
 def test_unconfigured_adapter_preserves_schema(self):
  value={'automation':{'worker':{'state':'healthy'}}};self.assertEqual(s.media_payload(value,{}),value)
 def test_nested_adapter_normalizes_keys_and_exact_worker_values(self):
  value={'automation':{'old-worker':{'state':'healthy'}},'events':[{'worker':'old-worker','detail':'Preserved evidence'}]};out=s.media_payload(value,{'key_aliases':{'old-worker':'media-import'},'value_aliases':{'old-worker':'media-import'}});self.assertIn('media-import',out['automation']);self.assertEqual(out['events'][0]['worker'],'media-import');self.assertEqual(out['events'][0]['detail'],'Preserved evidence');self.assertIn('old-worker',value['automation'])
 def test_collision_is_rejected(self):
  with self.assertRaises(ValueError):s.media_payload({'a':1,'b':2},{'key_aliases':{'a':'b'}})
 def test_unit_mapping_cannot_supply_shell_or_paths(self):
  for unit in ['service;id','../../worker.service','worker.service --flags','worker\n.service']:
   with patch.object(s,'configuration',return_value={'actions':{'cleanup':unit}}):
    with self.assertRaises(ValueError):s.staging_actions()
 def test_only_supported_actions(self):
  with patch.object(s,'configuration',return_value={'actions':{'other':'worker.service'}}):
   with self.assertRaises(ValueError):s.staging_actions()
 def test_missing_mapping_is_unconfigured(self):
  with patch.object(s,'configuration',return_value={}):self.assertEqual(s.staging_actions(),{})
if __name__=='__main__':unittest.main()
