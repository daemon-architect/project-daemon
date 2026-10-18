import unittest,tempfile
from pathlib import Path
from core import parse_xml,command,NSE_SCRIPTS,resolve
import test_selection
class NseTests(unittest.TestCase):
 def test_fixed_script_allowlist(self):
  argv=command('vulnerabilities',['192.0.2.1'],'fixture.xml');self.assertEqual(argv[argv.index('--script')+1],','.join(NSE_SCRIPTS));self.assertIn('--script-timeout',argv);self.assertNotIn('vuln',argv);self.assertNotIn('unsafe',argv)
 def test_single_target_required(self):
  fixture=test_selection.SelectionTests();fixture.setUp()
  with self.assertRaises(ValueError):resolve({**fixture.request,'profile':'vulnerabilities'},fixture.catalog)
 def test_structured_results_drop_raw_output(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'x.xml';p.write_text('<nmaprun><host><address addr="192.0.2.1" addrtype="ipv4"/><hostscript><script id="smb-vuln-ms17-010" output="SECRET_SENTINEL"><table><elem key="state">VULNERABLE</elem><elem key="id">CVE-2017-0143</elem></table></script><script id="unapproved" output="SECRET_SENTINEL"/></hostscript><runstats/><ports><port protocol="tcp" portid="443"><state state="open"/><script id="ssl-poodle" output="State: NOT VULNERABLE"/></port></ports></host><runstats><finished exit="success"/></runstats></nmaprun>')
   d=parse_xml(p,['192.0.2.1'],NSE_SCRIPTS);self.assertNotIn('SECRET_SENTINEL',str(d));self.assertNotIn('unapproved',str(d));self.assertEqual(d['hosts'][0]['scripts'][0]['state'],'VULNERABLE');self.assertEqual(d['hosts'][0]['scripts'][1]['state'],'NOT VULNERABLE');self.assertEqual(d['hosts'][0]['scripts'][1]['port'],443)
 def test_empty_findings_do_not_claim_clean(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'x.xml';p.write_text('<nmaprun><host><address addr="192.0.2.1" addrtype="ipv4"/></host><runstats><finished exit="success"/></runstats></nmaprun>');d=parse_xml(p,['192.0.2.1'],NSE_SCRIPTS);self.assertEqual(d['hosts'][0]['scripts'],[]);self.assertIn('does not establish',d['script_coverage_note'])
