import copy,json,pathlib,unittest
from site_definition import validate
class SiteDefinition(unittest.TestCase):
 def value(self):return json.loads(pathlib.Path(__file__).with_name('site.example.json').read_text())
 def test_five_segments_and_two_enterprise_segments(self):
  d=validate(self.value());self.assertEqual(len(d['zones']),5);self.assertEqual([x['vlan'] for x in d['zones'] if x['environment']=='Enterprise'],[80,20])
 def test_duplicate_segment_is_rejected(self):
  d=self.value();d['zones'].append(copy.deepcopy(d['zones'][0]))
  with self.assertRaises(ValueError):validate(d)
 def test_observed_timestamp_is_rejected(self):
  d=self.value();d['observed_at']=1
  with self.assertRaises(ValueError):validate(d)
 def test_secret_field_is_rejected(self):
  d=self.value();d['password']='<SECRET>'
  with self.assertRaises(ValueError):validate(d)
 def test_public_subnet_is_rejected(self):
  d=self.value();d['zones'][0]['subnet']='203.0.113.0/24'
  with self.assertRaises(ValueError):validate(d)
 def test_wrong_host_only_gateway_is_rejected(self):
  d=self.value();next(z for z in d['zones'] if z['host_only'])['gateway']='192.168.160.1'
  with self.assertRaises(ValueError):validate(d)
 def test_asset_must_belong_to_its_segment(self):
  d=self.value();d['zones'][0]['assets'][0]['address']='192.168.20.5'
  with self.assertRaises(ValueError):validate(d)
 def test_capture_feed_cannot_claim_an_address(self):
  d=self.value();d['capture_feed']['guest_ip']='192.168.80.99'
  with self.assertRaises(ValueError):validate(d)
 def test_live_link_state_in_static_config_is_rejected(self):
  d=self.value();d['zones'][0]['assets'][0]['configured_link']['up']=True
  with self.assertRaises(ValueError):validate(d)
if __name__=='__main__':unittest.main()
