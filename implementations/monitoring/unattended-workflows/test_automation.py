import unittest
from automation_probe import evaluate
from autonomy_observer import summarize
class AutomationTests(unittest.TestCase):
 def test_failed_integrity_is_finding(self):
  x=evaluate([],[],[{'Id':'daemon-aide-check.service','ExecMainStatus':'7'}]);self.assertEqual(x[0]['kind'],'security_finding')
 def test_integrity_execution_error(self):
  x=evaluate([],[],[{'Id':'daemon-aide-check.service','ExecMainStatus':'14'}]);self.assertEqual(x[0]['kind'],'workflow_failure')
 def test_elapsed_without_worker(self):
  x=evaluate([{'Id':'job.timer','ActiveState':'active','UnitFileState':'enabled','SubState':'elapsed'}],[],[]);self.assertEqual(len(x),1)
 def test_running_worker_not_stranded(self):
  self.assertEqual(evaluate([{'Id':'job.timer','ActiveState':'active','UnitFileState':'enabled','SubState':'elapsed'}],[{'Id':'job.service','ActiveState':'activating'}],[]),[])
 def test_completed_boot_only(self):
  t={'Id':'boot.timer','ActiveState':'active','UnitFileState':'enabled','SubState':'elapsed','TimersMonotonic':'{ OnBootUSec=3min }'}
  worker={'Id':'boot.service','ActiveState':'inactive','Result':'success','ExecMainStatus':'0','ExecMainExitTimestamp':'recorded'}
  self.assertEqual(evaluate([t],[worker],[]),[])
  worker.pop('ExecMainExitTimestamp');self.assertEqual(len(evaluate([t],[worker],[])),1)
 def test_soak_resets_on_gap(self):
  row={'available':True,'state':'healthy','issues':[]};out=summarize([row],{'observed_at':1,'healthy_since':1},1000);self.assertEqual(out['healthy_since'],1000)
 def test_soak_never_passes_unknown(self):
  out=summarize([{'available':False,'issues':[]}],{'observed_at':700000,'healthy_since':1},700010);self.assertFalse(out['observation_window_met'])
 def test_soak_seven_days(self):
  out=summarize([{'available':True,'state':'healthy','issues':[]}],{'observed_at':604800,'healthy_since':1},604802);self.assertTrue(out['observation_window_met'])
if __name__=='__main__':unittest.main()
