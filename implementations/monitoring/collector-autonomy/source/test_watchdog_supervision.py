import unittest
from watchdog_supervision import decision,recover,UNIT,recent_attempts
class SupervisionTests(unittest.TestCase):
    def check(self,data=None,**kw):
        args={'data':{'available':True,'observed_at':1000,'state':'attention'} if data is None else data,'now':1100,'paused':False,'enabled':True,'active':True,'attempts':[]};args.update(kw);return decision(**args)
    def test_current_security_findings_do_not_restart_guardian(self):self.assertEqual(self.check(),('healthy','guardian_current'))
    def test_missing_evidence_recovers(self):self.assertEqual(self.check({})[1],'refresh_guardian')
    def test_rewritten_file_timestamp_is_not_observation(self):self.assertEqual(self.check({'available':True,'updated_at':1100})[1],'refresh_guardian')
    def test_expired_and_future_observations_recover(self):
        for stamp in [800,1200,float('nan')]:
            with self.subTest(stamp=stamp):self.assertEqual(self.check({'available':True,'observed_at':stamp})[1],'refresh_guardian')
    def test_explicit_pause_is_respected(self):self.assertEqual(self.check({},paused=True)[0],'maintenance')
    def test_disabled_schedule_is_not_enabled_implicitly(self):self.assertEqual(self.check({},enabled=False)[1],'schedule_disabled_or_masked')
    def test_running_worker_is_not_duplicated(self):self.assertEqual(self.check({},running=True)[0],'waiting')
    def test_recovery_budget_and_cooldown_are_bounded(self):
        for attempts in [[1090],[100,500,900]]:self.assertEqual(self.check({},attempts=attempts)[1],'recovery_budget_or_cooldown')
    def test_only_fixed_collector_units_can_be_started(self):
        calls=[]
        def run(args):calls.append(args);return 0,''
        self.assertTrue(recover(run));self.assertEqual(calls,[['systemctl','start','--no-block',UNIT+'.timer'],['systemctl','start','--no-block',UNIT+'.service']])
    def test_invalid_receipt_shape_recovers(self):self.assertEqual(self.check([])[1],'refresh_guardian')
    def test_unknown_schedule_state_does_not_claim_disabled(self):self.assertEqual(self.check({},enabled=None)[1],'schedule_inspection_unavailable')
    def test_invalid_attempt_metadata_does_not_crash(self):self.assertEqual(recent_attempts([10**10000,float('nan'),None,True,'1000',1000],1100),[1000.0])
    def test_submission_failure_does_not_pass(self):self.assertFalse(recover(lambda a:(1,'')))
if __name__=='__main__':unittest.main()
