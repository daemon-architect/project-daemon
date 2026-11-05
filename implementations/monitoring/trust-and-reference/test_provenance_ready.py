import unittest
from provenance_ready import decision,APPS,MAX_AGE,COOLDOWN,Invalid
NOW=1000000;MEM=4*1024**3;DISK=10*1024**3

def snap(state='unavailable',reason='antivirus_signatures_stale',at=NOW-3600):return {'schema_version':1,'apps':[{'app':a,'state':state,'reason':reason,'observed_at':at} for a in APPS]}
class ReadinessTests(unittest.TestCase):
 def call(self,s=None,h=None,age=3600,mem=MEM,disk=DISK):return decision(s or snap(),h or [],NOW,age,mem,disk)
 def test_stale_signatures_hold(self):self.assertEqual(self.call(age=49*3600),'waiting_signatures')
 def test_fresh_signatures_resume_allowed_hold(self):self.assertEqual(self.call(),'ready')
 def test_antivirus_detection_never_auto_retried(self):self.assertEqual(self.call(snap(reason='antivirus_detection_or_incomplete_scan')),'blocked_security_review')
 def test_digest_mismatch_never_auto_retried(self):self.assertEqual(self.call(snap(reason='publisher_digest_mismatch')),'blocked_security_review')
 def test_current_review_is_not_retried_for_green(self):self.assertEqual(self.call(snap('review_required')),'evidence_current')
 def test_old_valid_evidence_gets_refreshed(self):self.assertEqual(self.call(snap('matches_reference',at=NOW-MAX_AGE)),'ready')
 def test_low_memory_holds(self):self.assertEqual(self.call(mem=1024**3),'waiting_resources')
 def test_low_disk_holds(self):self.assertEqual(self.call(disk=1024**3),'waiting_resources')
 def test_three_attempt_budget(self):self.assertEqual(self.call(h=[NOW-10000,NOW-20000,NOW-30000]),'retry_budget')
 def test_recent_attempt_cooldown(self):self.assertEqual(self.call(h=[NOW-100]),'retry_cooldown')
 def test_future_attempt_rejected(self):
  with self.assertRaises(Invalid):self.call(h=[NOW+1])
 def test_missing_app_cannot_shrink_scope(self):
  s=snap();s['apps'].pop()
  with self.assertRaises(Invalid):self.call(s)
 def test_future_reference_rejected(self):
  with self.assertRaises(Invalid):self.call(snap(at=NOW+1))
 def test_long_offline_reference_is_refreshed(self):self.assertEqual(self.call(snap('matches_reference',at=NOW-8*86400)),'ready')
 def test_expired_attempt_does_not_disable_recovery(self):self.assertEqual(self.call(h=[NOW-8*86400]),'ready')
if __name__=='__main__':unittest.main()
