import unittest
from scheduled_assessment import summarize,ALLOWED,TARGETS
class AssessmentTests(unittest.TestCase):
 def test_empty_report_has_no_package_evidence(self):
  self.assertEqual(summarize({'Results':[]}), (0,[]))
 def test_duplicate_matches_do_not_inflate_counts(self):
  v={'VulnerabilityID':'CVE-TEST','PkgName':'demo','InstalledVersion':'1','FixedVersion':'2','Severity':'HIGH'}
  n,f=summarize({'Results':[{'Packages':[{'Name':'demo'}],'Vulnerabilities':[v,v]}]});self.assertEqual((n,len(f)),(1,1));self.assertEqual(f[0]['FixedVersion'],'2')
 def test_raw_fields_are_not_exported(self):
  n,f=summarize({'Results':[{'Vulnerabilities':[{'VulnerabilityID':'CVE-TEST','Secret':'not-for-export','Description':'raw data'}]}]});self.assertNotIn('Secret',f[0]);self.assertNotIn('Description',f[0])
 def test_no_credentials_or_range_targets(self):
  self.assertFalse(any('shadow' in p or '.ssh' in p for p in ALLOWED));self.assertNotIn('../etc/shadow',ALLOWED);self.assertFalse(any('SANDBOX' in n or 'RANGE' in n for n,a,v in TARGETS))
if __name__=='__main__':unittest.main()
