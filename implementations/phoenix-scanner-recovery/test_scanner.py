"""Offline parser/target checks; no scanner, network or refresh command executed."""
import json,pathlib,tempfile,unittest
from unittest.mock import patch
import core,engines,diagnostics,evidence,maintain_templates
class Scanner(unittest.TestCase):
 def catalog(self):
  policy={'networks':[{'id':'e','environment':'enterprise','cidr':'192.168.123.0/24','enabled':True}]}
  inv={'available':True,'observed_at':1000,'guests':[{'vmid':100,'name':'Fixture','status':'running','addresses':['192.168.123.10']},{'vmid':101,'name':'Stopped','status':'stopped','addresses':['192.168.123.11']},{'vmid':102,'name':'Template','status':'running','template':True,'addresses':['192.168.123.12']}]}
  return core.catalog(inv,policy,1000)
 def test_inventory_excludes_stopped_and_template(self):self.assertEqual(len(self.catalog()['targets']),1)
 def test_stale_inventory_rejected(self):
  c=self.catalog();c['fresh']=False
  with self.assertRaises(ValueError):core.resolve({'kind':'network','target':'e','profile':'ports'},c)
 def test_arbitrary_target_rejected(self):
  with self.assertRaises(ValueError):core.resolve({'kind':'device','target':'unregistered','profile':'ports'},self.catalog())
 def test_disabled_target_rejected(self):
  c=self.catalog();c['targets'][0]['enabled']=False
  with self.assertRaises(ValueError):core.resolve({'kind':'network','target':'e','profile':'ports'},c)
 def test_network_intrusive_profile_rejected(self):
  with self.assertRaises(ValueError):core.resolve({'kind':'network','target':'e','profile':'vulnerabilities'},self.catalog())
 def test_selection_cannot_cross_environment(self):
  c=self.catalog()
  with self.assertRaises(ValueError):core.resolve({'kind':'selection','target':'range','profile':'ports','members':[c['targets'][0]['id']]},c)
 def test_extra_flags_rejected(self):
  with self.assertRaises(ValueError):core.resolve({'kind':'network','target':'e','profile':'ports','flags':'unapproved'},self.catalog())
 def test_command_bounds_and_fixed_scripts(self):
  a=core.command('vulnerabilities',['192.168.123.10'],'fixture.xml');self.assertIn('--unprivileged',a);self.assertEqual(a[a.index('--max-rate')+1],'25');self.assertEqual(a[a.index('--script')+1],','.join(core.NSE_SCRIPTS))
 def test_xml_filters_unrequested_host(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'fixture.xml';p.write_text('<nmaprun><host><address addr="192.168.123.99" addrtype="ipv4"/></host><runstats><finished exit="success"/></runstats></nmaprun>');v=core.parse_xml(p,['192.168.123.10']);self.assertEqual(v['hosts'],[]);self.assertTrue(v['nmap_success'])
 def test_nuclei_uses_fixed_templates(self):
  a=engines.command({'request':{'profile':'tls-vulnerabilities'},'service':{'scheme':'https','address':'192.168.123.10','port':443}},'out');self.assertEqual(a.count('-t'),3);self.assertIn('-dut',a);self.assertIn('-ni',a)
 def test_trivy_stale_db_rejected(self):
  with patch.object(engines,'db_ready',return_value=False),self.assertRaises(ValueError):engines.command({'request':{'profile':'artifact-vulnerabilities'}},'out')
 def test_no_packages_incomplete(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'result';p.write_text('{"Results":[]}');self.assertFalse(engines.parse(p,'artifact-vulnerabilities')['assessment_complete'])
 def test_service_port_mismatch_rejected(self):
  rows=diagnostics.service_catalog({'services':[{'id':'fixture','address':'192.168.123.10','port':8443,'url':'https://fixture.example.invalid:443'}]},self.catalog()['networks']);self.assertEqual(rows,[])
 def test_template_protocol_escape_rejected(self):
  text='id: expired-ssl\ninfo: {}\nhttp: []\nssl:\n  - address: "{{Host}}:{{Port}}"\n'
  with self.assertRaises(AssertionError):maintain_templates.validate('expired-ssl',text)
 def test_exposure_comparison_is_dated(self):
  v=evidence.exposure_changes([{'id':'fixture','request':{'kind':'device','target':'fixture','profile':'ports'},'state':'completed','requested_at':1,'finished_at':1,'comparison':{'newly_observed_open':[['192.168.123.10','tcp',443]]}}],now=100000);self.assertTrue(v['findings'][0]['historical'])
if __name__=='__main__':unittest.main()
