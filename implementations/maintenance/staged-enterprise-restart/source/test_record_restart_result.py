import json,pathlib,tempfile,time,unittest
import record_restart_result as p
class Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);b=pathlib.Path(self.tmp.name);self.state=b/'current.json';self.summary=b/'summary.json';self.project=b/'project.md';self.summary.write_text(json.dumps({'document':'# Security\n\n## E280 scheduled\n\nOriginal schedule.'}));self.project.write_text('# Project\n\n## E280 scheduled\n\nOriginal schedule.');self.payload={'state':'PASS_BOUNDED_SERVICE_ACCEPTANCE','observed_at':time.time(),'guest_count':11,'debug':'must-not-be-forwarded'}
 def call(self,fn=lambda note:True):return p.record(self.payload,self.state,self.summary,self.project,fn)
 def test_result_updates_real_record_surfaces_without_claiming_whole_completion(self):
  self.call();s=json.loads(self.state.read_text());self.assertEqual(s['guest_count'],11);self.assertFalse(s['completion']);d=json.loads(self.summary.read_text());self.assertIn('E-RESTART-20261101-PASS',d['document']);self.assertIn('E280 scheduled',self.project.read_text());self.assertNotIn('must-not-be-forwarded',self.state.read_text()+self.summary.read_text()+self.project.read_text())
 def test_same_receipt_does_not_duplicate_history(self):
  self.call();self.call();self.assertEqual(self.project.read_text().count('## E-RESTART'),1)
 def test_task_failure_is_explicit(self):
  self.call(lambda note:False);self.assertFalse(json.loads(self.state.read_text())['task_records_updated'])
 def test_invalid_or_stale_result_cannot_be_published(self):
  self.payload['observed_at']=time.time()-1000
  with self.assertRaises(AssertionError):self.call()
  self.assertFalse(self.state.exists())
if __name__=='__main__':unittest.main()
