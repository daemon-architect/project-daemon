import unittest,tempfile,time
from pathlib import Path
from core import catalog,resolve,command,parse_xml
class Tests(unittest.TestCase):
 def setUp(self):
  self.inv={'available':True,'observed_at':100,'guests':[{'vmid':1,'name':'Fixture','status':'running','addresses':['192.168.80.20','8.8.8.8','127.0.0.1','::1']}],'network_topology':{'zones':[]}}
  self.policy={'networks':[{'id':'enterprise','name':'Enterprise','cidr':'192.168.80.0/24','environment':'Enterprise','enabled':True}]}
  self.c=catalog(self.inv,self.policy,101)
  self.v={'kind':'device','target':self.c['targets'][0]['id'],'profile':'ports'}
 def test_only_pinned_private_inventory(self):self.assertEqual(resolve(self.v,self.c),['192.168.80.20'])
 def test_stale_and_future(self):
  for now in [99,701]:
   with self.assertRaises(ValueError):resolve(self.v,catalog(self.inv,self.policy,now))
 def test_arbitrary_target_and_flags(self):
  for v in [{**self.v,'target':'8.8.8.8'},{**self.v,'flags':'--script vuln'},{**self.v,'profile':'ports;id'},{**self.v,'kind':'shell'}]:
   with self.assertRaises(ValueError):resolve(v,self.c)
 def test_isolated(self):
  self.c['targets'][0]['enabled']=False
  with self.assertRaises(ValueError):resolve(self.v,self.c)
 def test_network_service_rejected(self):
  with self.assertRaises(ValueError):resolve({'kind':'network','target':'enterprise','profile':'services'},self.c)
 def test_network_bounded(self):
  self.c['targets']=[{**self.c['targets'][0],'address':'192.168.80.'+str(n)} for n in range(1,66)]
  with self.assertRaises(ValueError):resolve({'kind':'network','target':'enterprise','profile':'ports'},self.c)
 def test_registered_address_labelled_and_stopped_guests_excluded(self):
  self.inv['guests'] += [{'vmid':2,'name':'Agentless','status':'running','addresses':[]},{'vmid':3,'name':'Stopped','status':'stopped','addresses':[]}]
  services=[{'id':'agentless','vmid':2,'address':'192.168.80.21'},{'id':'stopped','vmid':3,'address':'192.168.80.22'},{'id':'unknown','vmid':99,'address':'192.168.80.23'}]
  c=catalog(self.inv,self.policy,101,services)
  self.assertEqual(len(c['targets']),2);self.assertEqual(c['targets'][1]['address_source'],'registered service address')
 def test_duplicate_service_address_is_not_duplicated(self):
  c=catalog(self.inv,self.policy,101,[{'id':'same','vmid':1,'address':'192.168.80.20'}]);self.assertEqual(len(c['targets']),1)
 def test_command_no_shell_or_scripts(self):
  cmd=command('ports',['192.168.80.20'],'/tmp/result.xml');self.assertNotIn('--script',cmd);self.assertIn('--unprivileged',cmd);self.assertIn('-n',cmd)
 def test_xml_excludes_unexpected_addresses_and_banners(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'x';p.write_text('<nmaprun><host><status state="up" reason="user-set"/><address addr="192.168.80.20" addrtype="ipv4"/><ports><port protocol="tcp" portid="443"><state state="open"/><service name="https" product="do-not-export"/></port></ports></host><host><address addr="8.8.8.8" addrtype="ipv4"/></host><runstats><finished exit="success"/></runstats></nmaprun>')
   r=parse_xml(p,['192.168.80.20']);self.assertEqual(len(r['hosts']),1);self.assertNotIn('do-not-export',str(r));self.assertTrue(r['nmap_success'])
if __name__=='__main__':unittest.main()
