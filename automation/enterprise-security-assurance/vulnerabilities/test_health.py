import unittest
from vulnerability_health import evaluate
class HealthTests(unittest.TestCase):
 def test_stale_is_not_clean(self):self.assertEqual(evaluate({'available':True,'observed_at':1},200000)['issues'][0]['kind'],'assessment-unavailable')
 def test_failed_host_reports_gap(self):self.assertEqual(evaluate({'available':True,'observed_at':100,'hosts':[{'name':'Git','state':'assessment-failed'}]},101)['issues'][0]['kind'],'assessment-failed')
 def test_matches_are_not_compromise_claims(self):
  issue=evaluate({'available':True,'observed_at':100,'hosts':[{'name':'Git','state':'assessed','severity_counts':{'HIGH':1}}]},101)['issues'][0];self.assertEqual(issue['severity'],'warning');self.assertIn('not proof of compromise',issue['message'])
 def test_clean_fresh_has_no_warning(self):self.assertEqual(evaluate({'available':True,'observed_at':100,'hosts':[{'name':'Git','state':'assessed','severity_counts':{}}]},101)['issues'],[])
