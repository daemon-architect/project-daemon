import unittest
from route_proof import parse
class RouteProofTests(unittest.TestCase):
 def sample(self):return 'all tcp 192.0.2.2:443 <- 192.0.2.1:49215       FIN_WAIT_2:FIN_WAIT_2\n   age 00:00:01, expires in 00:01:30\n   id: fixture route-to: 192.0.2.3@wg4\n   origif: vlan0.80\n'
 def test_verified(self):self.assertEqual(len(parse(self.sample(),'192.0.2.1')),1)
 def test_wrong_path_age_source_port(self):
  for old,new in [('wg4','igb0'),('00:00:01','00:00:26'),('192.0.2.1:','192.0.2.4:'),('49215','49100'),('vlan0.80','wg1')]:self.assertEqual(parse(self.sample().replace(old,new),'192.0.2.1'),[])
 def test_adjacent_state_cannot_supply_route(self):
  text=self.sample().replace(' route-to: 192.0.2.3@wg4','')+'all tcp 192.0.2.2:443 <- 192.0.2.4:49215       ESTABLISHED:ESTABLISHED\n route-to: 192.0.2.3@wg4\n origif: vlan0.80\n'
  self.assertEqual(parse(text,'192.0.2.1'),[])
  self.assertEqual(parse(text.replace('all tcp 192.0.2.2:443 <- 192.0.2.4','all udp 192.0.2.2:443 <- 192.0.2.4'),'192.0.2.1'),[])
