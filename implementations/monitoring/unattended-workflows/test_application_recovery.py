import unittest
from application_recovery import decision
class RecoveryTests(unittest.TestCase):
 def setUp(self):self.unit={'ActiveState':'failed','LoadState':'loaded','UnitFileState':'enabled','Result':'exit-code'}
 def test_failed_service_allowed(self):self.assertEqual(decision(self.unit,[],10000),'start_failed_service')
 def test_intentionally_stopped_is_preserved(self):
  self.unit['ActiveState']='inactive';self.assertEqual(decision(self.unit,[],10000),'no_failed_service')
 def test_disabled_preserved(self):
  self.unit['UnitFileState']='disabled';self.assertEqual(decision(self.unit,[],10000),'not_enabled')
 def test_budget_and_cooldown(self):
  self.assertEqual(decision(self.unit,[9900],10000),'cooldown');self.assertEqual(decision(self.unit,[100,200,300],10000),'daily_budget_exhausted')
 def test_future_attempt_blocks(self):self.assertEqual(decision(self.unit,[10001],10000),'clock_regressed')
 def test_safety_gates(self):
  for kw,expected in [('paused','paused'),('updating','update_in_progress')]:self.assertEqual(decision(self.unit,[],10000,**{kw:True}),expected)
  self.assertEqual(decision(self.unit,[],10000,dependencies_ready=False),'dependency_unavailable')
  self.assertEqual(decision(self.unit,[],10000,capacity_ready=False),'capacity_unavailable')
 def test_settling_and_unknown_age(self):
  self.assertEqual(decision(self.unit,[],10000,failed_seconds=30),'failure_settling')
  self.assertEqual(decision(self.unit,[],10000,failed_seconds=None),'failure_age_unavailable')
 def test_unknown_failure_not_retried(self):
  self.unit['Result']='dependency';self.assertEqual(decision(self.unit,[],10000),'unrecognized_failure')
if __name__=='__main__':unittest.main()
