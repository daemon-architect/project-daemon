import unittest
import test_policy as fixtures
from policy import validate
class WebPolicy(unittest.TestCase):
 def inputs(self):return fixtures.FunctionalPolicy().inputs()
 def test_content_contract_keeps_same_private_egress(self):
  cfg,t=self.inputs();before=validate(cfg,t,['192.168.80.1']);cfg['https'][0].update(max_body_bytes=524288,body_contains=['Expected page'],body_excludes=['You are offline']);self.assertEqual(validate(cfg,t,['192.168.80.1']),before)
 def test_unbounded_or_boolean_body_limit_is_refused(self):
  for limit in [True,0,1048577]:
   cfg,t=self.inputs();cfg['https'][0]['max_body_bytes']=limit
   with self.assertRaises(ValueError):validate(cfg,t,['192.168.80.1'])
 def test_malformed_marker_lists_are_refused(self):
  for value in ['string',[True],['x'*257],['x']*9]:
   cfg,t=self.inputs();cfg['https'][0]['body_contains']=value
   with self.assertRaises(ValueError):validate(cfg,t,['192.168.80.1'])
 def test_unknown_content_field_is_refused(self):
  cfg,t=self.inputs();cfg['https'][0]['unreviewed_field']=True
  with self.assertRaises(ValueError):validate(cfg,t,['192.168.80.1'])
if __name__=='__main__':unittest.main()
