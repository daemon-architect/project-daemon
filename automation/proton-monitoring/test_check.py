import unittest
from check import assess
class HealthTests(unittest.TestCase):
 def sample(self):return {'available':True,'observed_at':100,'vpn_egress':{'available':True,'handshake_age_seconds':30,'proton_reachable':True,'interface_up':True,'tunnel_probe_passed':True,'gateway_status':'Online'}}
 def test_healthy(self):self.assertEqual(assess(self.sample(),105)[0],0)
 def test_latency_warning_is_not_outage(self):
  d=self.sample();d['vpn_egress']['gateway_status']='Latency';code,text=assess(d,105);self.assertEqual(code,0);self.assertIn('latency warning',text)
 def test_failed_evidence(self):
  for k in ['proton_reachable','interface_up','tunnel_probe_passed']:
   d=self.sample();d['vpn_egress'][k]=False;self.assertEqual(assess(d,105)[0],1)
 def test_stale_or_missing(self):
  self.assertEqual(assess(self.sample(),200)[0],2);self.assertEqual(assess({},105)[0],2)
 def test_expired_handshake(self):
  d=self.sample();d['vpn_egress']['handshake_age_seconds']=180;self.assertEqual(assess(d,105)[0],1)
 def test_untrusted_location_not_displayed(self):
  d=self.sample();d['vpn_egress']['location']={'server':'sensitive value'};code,text=assess(d,105);self.assertEqual(code,0);self.assertNotIn('sensitive',text)
 def test_follows_current_location(self):
  d=self.sample();d['vpn_egress']['location']={'server':'US#123'};self.assertIn('US#123',assess(d,105)[1]);d['vpn_egress']['location']={'server':'NL#456'};self.assertIn('NL#456',assess(d,105)[1]);self.assertNotIn('US#123',assess(d,105)[1])
if __name__=='__main__':unittest.main()
