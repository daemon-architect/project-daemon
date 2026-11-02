import unittest
from render_templates import render
class Rendering(unittest.TestCase):
 def setUp(self):self.v={'download_fqdn':'download.example.invalid','download_address':'192.0.2.10','vpn_gateway':'192.0.2.1','vpn_client_address':'192.0.2.2'}
 def test_complete_valid_values(self):self.assertEqual(render("x='<DOWNLOAD_FQDN>';y='<VPN_GATEWAY>'",self.v),"x='download.example.invalid';y='192.0.2.1'")
 def test_dns_cannot_inject_python(self):
  self.v['download_fqdn']="x';print('bad')#"
  with self.assertRaises(ValueError):render('pass',self.v)
 def test_invalid_address_holds(self):
  self.v['vpn_gateway']='not-an-address'
  with self.assertRaises(ValueError):render('pass',self.v)
 def test_missing_placeholder_holds(self):
  with self.assertRaises(ValueError):render("x='<MISSING>'",self.v)
if __name__=='__main__':unittest.main()
