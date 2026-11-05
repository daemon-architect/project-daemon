import pathlib,importlib.util,sys
_repo=pathlib.Path(__file__).resolve().parents[3]
for _name,_source in [('daemon_kernel_applicability',_repo/'implementations/kernel-applicability/kernel_applicability.py'),('daemon_package_observers',_repo/'implementations/enterprise-package-coverage/observer_transport.py')]:
 _spec=importlib.util.spec_from_file_location(_name,_source);_mod=importlib.util.module_from_spec(_spec);sys.modules[_name]=_mod;_spec.loader.exec_module(_mod)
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
 def test_missing_profiles_cannot_reduce_expected_scope(self):
  from scheduled_assessment import package_observers
  extra=package_observers.targets('/definitely-missing-site-profile')
  self.assertEqual(len(TARGETS)+len(extra),13);self.assertEqual({x['name'] for x in extra},{'WAZUH','QUORUM-01'});self.assertTrue(all(x.get('profile_unavailable') for x in extra))
if __name__=='__main__':unittest.main()
