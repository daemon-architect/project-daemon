import unittest,sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[2]/'automation'/'investigations'))
import worker
class Tests(unittest.TestCase):
 def case(self):return {'id':'a'*24,'source':'192.0.2.10','destination':'198.51.100.2','first_seen':1000,'last_seen':1100,'titles':['MALWARE test']}
 def test_scope_and_bounds(self):
  q=worker.query(self.case());self.assertEqual(q['size'],150);self.assertEqual(q['timeout'],'15s');self.assertNotIn('query_string',str(q));self.assertNotIn('message',q['_source']);self.assertNotIn('url.full',q['_source'])
 def test_invalid_address(self):
  c=self.case();c['source']='* OR *'
  with self.assertRaises(ValueError):worker.query(c)
 def test_no_results_not_clean(self):
  r=worker.assess(self.case(),{'hits':{'total':{'value':0,'relation':'eq'},'hits':[]}},1200);self.assertEqual(r['status'],'inconclusive');self.assertEqual(r['checks'][2]['status'],'coverage_gap')
 def test_alert_not_compromise_verdict(self):
  r=worker.assess(self.case(),{'hits':{'total':{'value':200,'relation':'eq'},'hits':[{'_source':{'rule':{'name':'test'}}}]}},1200);self.assertEqual(r['status'],'review_required');self.assertTrue(r['truncated']);self.assertIn('not established',r['summary'])
 def test_playbook_selection(self):
  c=self.case();self.assertEqual(worker.family(c),'Malware / command-and-control');c['titles']=['DNS'];self.assertEqual(worker.family(c),'DNS investigation')
if __name__=='__main__':unittest.main()
