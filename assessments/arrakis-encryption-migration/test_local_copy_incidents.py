import unittest
from local_copy_incidents import incidents

class CopyAlerts(unittest.TestCase):
    def setUp(self):
        self.live = {'available': True, 'checked_at': 1000, 'observed_at': 1000, 'state': 'copying'}

    def test_running_is_not_a_failure(self):
        self.assertEqual(incidents(self.live, 1000), [])

    def test_stop_alerts_immediately(self):
        self.assertEqual(incidents(dict(self.live, state='STOP'), 1000)[0]['status'], 'failed')

    def test_dead_worker_is_not_healthy(self):
        self.assertEqual(incidents(dict(self.live, observed_at=100), 1000)[0]['id'], 'migration:local-stale')

    def test_unavailable_observer_does_not_reuse_healthy_state(self):
        self.assertEqual(incidents(dict(self.live, available=False), 1000)[0]['id'], 'migration:local-unavailable')

    def test_transfer_completion_still_requires_acceptance(self):
        self.assertEqual(incidents(dict(self.live, state='READY_FOR_LOCAL_CONTENT_VERIFICATION'), 1000)[0]['status'], 'degraded')

    def test_undeployed_phase_does_not_raise_false_alarm(self):
        self.assertEqual(incidents(None, 1000), [])

    def test_acceptance_failure_alerts(self):
        for result in ['STOP','STOP_TIMEOUT']:
            self.assertEqual(incidents(dict(self.live, acceptance_state=result),1000)[0]['status'],'failed')

    def test_acceptance_does_not_claim_cutover(self):
        r=incidents(dict(self.live,state='READY_FOR_LOCAL_CONTENT_VERIFICATION',acceptance_state='PASS_BOUNDED_ACCEPTANCE'),1000)[0]
        self.assertEqual(r['id'],'migration:local-final-sync')
        self.assertEqual(r['status'],'degraded')

    def test_waiting_for_healthy_copy_is_not_failure(self):
        self.assertEqual(incidents(dict(self.live,acceptance_state='WAITING_FOR_CATCHUP'),1000),[])

    def test_verified_production_clears_pending_cutover(self):
        value=dict(self.live,state='PRODUCTION_ENCRYPTED_VERIFIED',production_paths_changed=True,cutover_approved=True,completed=13,total=13,acceptance_state='PASS_BOUNDED_ACCEPTANCE')
        self.assertEqual(incidents(value,1000),[])

    def test_incomplete_production_evidence_is_not_success(self):
        value=dict(self.live,state='PRODUCTION_ENCRYPTED_VERIFIED',production_paths_changed=True,cutover_approved=True,completed=12,total=13,acceptance_state='PASS_BOUNDED_ACCEPTANCE')
        self.assertEqual(incidents(value,1000)[0]['status'],'failed')

    def test_production_requires_path_and_acceptance_proof(self):
        value=dict(self.live,state='PRODUCTION_ENCRYPTED_VERIFIED',completed=13,total=13)
        self.assertEqual(incidents(value,1000)[0]['status'],'failed')

if __name__ == '__main__':
    unittest.main()
