import pathlib,sys
sys.path.append(str(pathlib.Path(__file__).resolve().parents[2]/'collector-autonomy'/'source'))
import unittest
from automation_probe import evaluate, integrity_evidence
from autonomy_observer import summarize, collect
from unittest.mock import patch
import json,time,subprocess
class AutomationTests(unittest.TestCase):
 def test_integrity_source_age_not_worker_age(self):
  v={'observed_at':1767225600,'report_date':'20251229T000000Z','status':'review_required','baseline_changed':False}
  self.assertFalse(integrity_evidence(v,1767225600)['available'])
  v['report_date']='20260101T000000Z'
  self.assertTrue(integrity_evidence(v,1767225600)['available'])
  self.assertFalse(integrity_evidence(v,1767225600+36*3600+1)['available'])
 def test_integrity_invalid_missing_or_future_source(self):
  for date in [None,'invalid','20260102T000000Z']:
   v={'observed_at':1767225600,'report_date':date,'status':'review_required','baseline_changed':False}
   self.assertFalse(integrity_evidence(v,1767225600)['available'])
  self.assertFalse(integrity_evidence({},1767225600)['available'])
 def test_integrity_failed_worker_or_nonfinite_timestamp(self):
  v={'observed_at':1767225600,'report_date':'20260101T000000Z','status':'source_stale','baseline_changed':False}
  self.assertFalse(integrity_evidence(v,1767225600)['available'])
  v.update(status='review_required',observed_at=float('nan'))
  self.assertFalse(integrity_evidence(v,1767225600)['available'])

 def test_forced_probe_never_transmits_code(self):
  target={'name':'test','address':'host.example','timers':[],'services':[],'forced_probe':True,'known_hosts':'/protected/hosts','identity_file':'/protected/key'}
  with patch('autonomy_observer.subprocess.run',return_value=subprocess.CompletedProcess([],0,json.dumps({'available':True,'observed_at':time.time(),'issues':[],'state':'healthy'}),'')) as run:
   self.assertTrue(collect(target,'secret-source-sentinel')['available']);args=run.call_args.args[0]
   self.assertEqual(args[-1],'autonomy-probe');self.assertNotIn('secret-source-sentinel',' '.join(args));self.assertIn('StrictHostKeyChecking=yes',args)
 def test_forced_probe_rejects_guest_exec(self):
  target={'name':'test','address':'host.example','timers':[],'services':[],'forced_probe':True,'guest_id':1}
  with patch('autonomy_observer.subprocess.run') as run:
   self.assertFalse(collect(target,'')['available']);run.assert_not_called()
 def test_security_gate_preserves_attention(self):
  row={'Id':'daemon-seerr-auto-update.service','ExecMainStatus':'1','SecurityGateBlocked':True}
  self.assertEqual(evaluate([],[],[row])[0]['kind'],'security_gate')
  row.pop('SecurityGateBlocked');self.assertEqual(evaluate([],[],[row])[0]['kind'],'workflow_failure')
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
  row={'available':True,'state':'healthy','issues':[]};out=summarize([row],{'observed_at':1,'healthy_since':1,'workflow_state':'healthy'},1000);self.assertEqual(out['healthy_since'],1000)
 def test_soak_never_passes_unknown(self):
  out=summarize([{'available':False,'issues':[]}],{'observed_at':700000,'healthy_since':1,'workflow_state':'healthy'},700010);self.assertFalse(out['observation_window_met'])
 def test_soak_seven_days(self):
  out=summarize([{'available':True,'state':'healthy','issues':[]}],{'observed_at':604800,'healthy_since':1,'workflow_state':'healthy'},604802);self.assertTrue(out['observation_window_met'])
if __name__=='__main__':unittest.main()
