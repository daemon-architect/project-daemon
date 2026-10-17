import unittest
from exit_identity import assess
class ExitIdentityTests(unittest.TestCase):
 def valid(self):return {'observed_at':100,'peer_identity':'fixture','status':'verified','route_verified':True,'route_interface':'wg4','address':'8.8.8.8'}
 def test_verified(self):self.assertEqual(assess(self.valid(),'fixture',True,101)['status'],'verified')
 def test_offline(self):self.assertNotIn('address',assess(self.valid(),'fixture',False,101))
 def test_stale_future(self):
  for now in [99,191]:self.assertNotIn('address',assess(self.valid(),'fixture',True,now))
 def test_switched_profile(self):self.assertNotIn('address',assess(self.valid(),'other',True,101))
 def test_route_proof_required(self):
  for key,value in [('route_interface','igb0'),('route_verified',False),('status','failed'),('address','127.0.0.1')]:
   d=self.valid();d[key]=value;self.assertNotIn('address',assess(d,'fixture',True,101))
 def test_missing(self):self.assertNotIn('address',assess({},'fixture',True,101))
