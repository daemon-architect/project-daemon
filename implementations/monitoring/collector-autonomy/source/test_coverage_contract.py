import importlib.util,pathlib,unittest
P=pathlib.Path(__file__).parent
spec=importlib.util.spec_from_file_location('coverage_under_test',P/'coverage_freshness.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class FreshnessTests(unittest.TestCase):
    def test_update_contract_present_once(self):
        rows=[r for r in m.TARGETS if r[0]=='updates']
        self.assertEqual(rows,[('updates','internet-updates-current.json','daemon-internet-update-control',1500,[])])
    def test_service_directory_has_a_guarded_freshness_contract(self):
        rows=[r for r in m.TARGETS if r[0]=='services']
        self.assertEqual(rows,[('services','services-current.json','daemon-service-directory',180,[])])
        self.assertLess(120+45+1,rows[0][3])
    def test_current_hold_is_not_reported_as_stale(self):
        data={'available':True,'observed_at':1000,'state':'held','installation_holds':['example.timer']}
        self.assertEqual(m.problems(data,1500,[],1100),[])
    def test_expired_readiness_requires_recovery(self):
        self.assertTrue(m.problems({'available':True,'observed_at':1000},1500,[],2600))
    def test_timestamp_rewrite_cannot_hide_missing_observation(self):
        self.assertTrue(m.problems({'available':True,'updated_at':3000},1500,[],3001))
    def test_current_failed_producer_remains_an_issue(self):
        self.assertTrue(m.problems({'available':False,'observed_at':1000},1500,[],1100))
    def test_retries_remain_bounded(self):
        self.assertFalse(m.permitted([1000,2000,3000],10000))
        self.assertFalse(m.permitted([1000],1200))
        self.assertTrue(m.permitted([],10000))
    def test_supervision_must_have_current_positive_evidence(self):
        good={'available':True,'observed_at':1000,'state':'healthy'}
        self.assertEqual(m.supervision_row(good,1100)['state'],'healthy')
        self.assertEqual(m.supervision_row(good,1300)['state'],'attention')
        self.assertEqual(m.supervision_row({},1100)['state'],'attention')
        self.assertEqual(m.supervision_row([],1100)['state'],'attention')
    def test_current_supervision_failure_remains_visible(self):
        bad={'available':True,'observed_at':1000,'state':'attention'}
        row=m.supervision_row(bad,1100)
        self.assertEqual(row['state'],'attention');self.assertEqual(row['unit'],'phoenix-watchdog')
    def test_offline_range_is_not_powered_on_by_contract(self):
        inv={'available':True,'observed_at':1000,'guests':[{'vmid':680,'name':'RANGE-SRV-SCAN01','status':'stopped'}]}
        self.assertTrue(m.expected_offline('scanner',inv,1100))
        self.assertFalse(m.expected_offline('updates',inv,1100))
if __name__=='__main__':unittest.main()
