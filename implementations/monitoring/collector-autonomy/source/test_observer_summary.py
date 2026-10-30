import importlib.util,pathlib,unittest
p=pathlib.Path(__file__).parent/'autonomy_observer.py';spec=importlib.util.spec_from_file_location('observer_summary_under_test',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def rows(kind=None):return [{'name':'example','available':True,'state':'attention' if kind else 'healthy','issues':[{'kind':kind}] if kind else []}]
class SummaryTests(unittest.TestCase):
    def test_findings_remain_attention_and_counted(self):
        value=m.summarize(rows('security_finding'),{},1000)
        self.assertEqual(value['state'],'attention');self.assertEqual(value['issue_count'],1);self.assertEqual(value['security_finding_count'],1);self.assertEqual(value['workflow_state'],'healthy')
    def test_workflow_window_continues_with_visible_findings(self):
        prev={'observed_at':1000,'workflow_state':'healthy','state':'attention','healthy_since':900}
        value=m.summarize(rows('security_finding'),prev,1100)
        self.assertEqual(value['healthy_observation_seconds'],200)
    def test_actual_failure_resets_observation(self):
        value=m.summarize(rows('workflow_failure'),{'observed_at':1000,'healthy_since':900,'workflow_state':'healthy'},1100)
        self.assertIsNone(value['healthy_since']);self.assertFalse(value['observation_window_met'])
    def test_observation_gap_resets_window(self):
        value=m.summarize(rows(),{'observed_at':1000,'healthy_since':900,'workflow_state':'healthy'},2000)
        self.assertEqual(value['healthy_since'],2000)
    def test_window_does_not_equal_full_security_acceptance(self):
        value=m.summarize(rows('security_finding'),{'observed_at':604800,'healthy_since':0,'workflow_state':'healthy'},604900)
        self.assertTrue(value['observation_window_met']);self.assertEqual(value['state'],'attention');self.assertIn('pending',value['completion'])
if __name__=='__main__':unittest.main()
