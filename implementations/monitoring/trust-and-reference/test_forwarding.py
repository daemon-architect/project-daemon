import unittest,copy,time,datetime,pathlib,sys
from forwarding import trust_evidence,readiness_evidence
class ForwardingTests(unittest.TestCase):
 def setUp(self):
  self.now=time.time();self.report=datetime.datetime.fromtimestamp(self.now,datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ');self.t={'schema':'daemon.trust-policy.v1','available':True,'observed_at':self.now,'state':'current_policy_verified','source_report':self.report,'baseline_accepted':False,'system_trust_changed':False,'baseline_unchanged':True,'unapproved_local_policy_inputs':0,'unapproved_vendor_policy_inputs':0,'local_anchor_count':0,'unrecognized_local_anchor_count':0,'derived_certificates':118,'missing_historical_trust_paths':175,'missing_paths_still_required':0,'missing_paths_outside_current_policy':175,'vendor_sources':{'checked':10,'mismatches':0},'legacy_policy_link_verified':True,'derived_export':{'missing':0,'unexpected':0,'different':0},'compatibility_links':{'missing':0,'unexpected':0,'different':0}};self.r={'schema':'daemon.reference-readiness.v1','available':True,'observed_at':self.now,'state':'evidence_current','baseline_accepted':False,'attempt_budget_per_24h':3,'retry_cooldown_seconds':7200,'signature_age_limit_seconds':172800,'refresh_after_seconds':79200,'recent_attempts':1}
 def test_current_native_projection(self):self.assertTrue(trust_evidence(self.t,self.now,self.report)['available'])
 def test_no_raw_fields(self):
  self.t['secret']='fixture';self.t['vendor_sources']['reference']='raw';x=trust_evidence(self.t,self.now,self.report);self.assertNotIn('secret',x);self.assertNotIn('reference',x['vendor_sources'])
 def test_wrong_report_rejected(self):self.assertFalse(trust_evidence(self.t,self.now,'20000101T000000Z')['available'])
 def test_stale_future_rejected(self):
  for n in [self.now-36*3600-1,self.now+1,float('nan')]:
   self.t['observed_at']=n;self.assertFalse(trust_evidence(self.t,self.now,self.report)['available'])
 def test_boolean_counter_rejected(self):
  self.t['derived_certificates']=True;self.assertFalse(trust_evidence(self.t,self.now,self.report)['available'])
 def test_inconsistent_verified_state_rejected(self):
  self.t['derived_export']['different']=1;self.assertFalse(trust_evidence(self.t,self.now,self.report)['available'])
 def test_valid_review_stays_review(self):
  self.t['state']='review_required';self.t['derived_export']['different']=1;self.assertEqual(trust_evidence(self.t,self.now,self.report)['state'],'review_required')
 def test_changed_baseline_rejected(self):
  self.t['baseline_unchanged']=False;self.assertFalse(trust_evidence(self.t,self.now,self.report)['available'])
 def test_ready_not_claimed_as_completed(self):
  self.r['state']='ready';x=readiness_evidence(self.r,self.now);self.assertEqual(x['state'],'ready');self.assertNotIn('success',x)
 def test_recovery_status_expires(self):self.assertFalse(readiness_evidence(self.r,self.now+3601)['available'])
 def test_policy_drift_rejected(self):
  self.r['attempt_budget_per_24h']=999;self.assertFalse(readiness_evidence(self.r,self.now)['available'])
 def test_unbounded_or_boolean_attempt_rejected(self):
  for n in [True,4,-1]:self.r['recent_attempts']=n;self.assertFalse(readiness_evidence(self.r,self.now)['available'])
 def test_unknown_state_rejected(self):
  self.r['state']='all_clear';self.assertFalse(readiness_evidence(self.r,self.now)['available'])
if __name__=='__main__':unittest.main()

class FindingsTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  import runpy
  cls.ns=runpy.run_path(str(pathlib.Path(__file__).parent/'automation_probe.py'),run_name='test_current_probe')
 def finding(self,trust):
  return self.ns['native_integrity_findings']({'available':True,'status':'review_required','entries':5,'baseline_changed':False,'validation':{'available':True,'trust_policy':trust,'metadata':{k:0 for k in ['metadata_unavailable','world_writable_regular_files','unowned_privileged_regular_files','unowned_capability_files','unexpected_missing_paths']},'checks':[{'state':'pass'}]}})
 def test_failed_trust_adds_review_and_keeps_original(self):
  x=self.finding({'available':False});self.assertEqual(len(x),2);self.assertIn('Dated integrity',x[0]['reason']);self.assertIn('trust policy',x[1]['reason'])
 def test_current_trust_does_not_erase_original(self):
  x=self.finding({'available':True,'state':'current_policy_verified'});self.assertEqual(len(x),1);self.assertIn('Dated integrity',x[0]['reason'])
 def test_legacy_host_without_component_remains_supported(self):self.assertEqual(len(self.finding(None)),1)
