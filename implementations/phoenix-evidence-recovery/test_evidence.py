"""Synthetic-state checks. No collectors, targets, credentials or exercises run."""
import copy,json,pathlib,tempfile,unittest
from unittest.mock import patch
import environment_api as env,exercise_api as exercise,lab_recovery as recovery,alert_details as details
class Evidence(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=pathlib.Path(self.tmp.name);self.now=2000000000
 def tearDown(self):self.tmp.cleanup()
 def model(self):return {'observed_at':self.now,'sources':[{'id':'proton','status':'current','observed_at':self.now,'max_age_seconds':60}], 'nodes':[{'id':'node','source':'proton','status':'healthy'}],'checks':[],'paths':[{'id':'media','status':'verified'}],'incidents':[]}
 def payload(self,data):
  p=self.root/'model.json';p.write_text(json.dumps(data))
  with patch.object(env,'PATH',p),patch.object(env.time,'time',return_value=self.now):return env.payload()
 def test_missing_model_unavailable(self):
  with patch.object(env,'PATH',self.root/'absent'):self.assertFalse(env.payload()['available'])
 def test_recent_model_preserved(self):self.assertEqual(self.payload(self.model())['nodes'][0]['status'],'healthy')
 def test_stale_model_demotes_claims(self):
  d=self.model();d['observed_at']-=181;v=self.payload(d);self.assertTrue(v['stale']);self.assertEqual(v['nodes'][0]['status'],'unknown');self.assertEqual(v['paths'][0]['status'],'unknown')
 def test_expired_source_demotes_dependent_path(self):
  d=self.model();d['sources'][0]['observed_at']-=61;v=self.payload(d);self.assertEqual(v['sources'][0]['status'],'unknown');self.assertEqual(v['paths'][0]['status'],'unknown')
 def test_future_model_over_tolerance_stale(self):
  d=self.model();d['observed_at']+=6;self.assertTrue(self.payload(d)['stale'])
 def test_case_summary_excludes_deep_fields(self):
  p=self.root/'cases.json';p.write_text(json.dumps({'observed_at':self.now,'sources':[],'cases':[{'id':'a'*24,'alerts':[1],'context':{},'next_steps':[],'interpretation':'synthetic','title':'Fixture'}]}))
  with patch.object(env,'CASE_PATH',p),patch.object(env.time,'time',return_value=self.now):
   self.assertNotIn('alerts',env.cases()['cases'][0]);self.assertIn('alerts',env.cases('a'*24)['case'])
 def test_invalid_case_id(self):
  with self.assertRaises(ValueError):env.cases('../escape')
 def test_exercise_all_catalog_starts(self):
  for name in ['access','injection','logging','configuration','supply','crypto','design','authentication','integrity','exceptions']:self.assertEqual(exercise.validate({'action':'start','exercise':name})['exercise'],name)
 def test_exercise_rejects_extra_target(self):
  with self.assertRaises(ValueError):exercise.validate({'action':'start','exercise':'access','target':'unapproved'})
 def test_exercise_run_id_rejected(self):
  with self.assertRaises(ValueError):exercise.validate({'action':'reset','run':'../escape'})
 def test_exercise_request_shape(self):
  v={'action':'request','run':'a'*32,'operation':'probe','payload':{}};self.assertEqual(exercise.validate(v),v)
  with self.assertRaises(ValueError):exercise.validate({**v,'operation':'shell'})
 def test_recovery_missing_is_stale(self):
  with patch.object(recovery,'STATE',self.root/'absent'):self.assertTrue(recovery.read()['stale'])
 def test_recovery_age_and_group(self):
  p=self.root/'recovery.json';p.write_text(json.dumps({'observed_at':self.now-181,'groups':[{'id':'fixture'}]}))
  with patch.object(recovery,'STATE',p),patch.object(recovery.time,'time',return_value=self.now):self.assertTrue(recovery.read()['stale']);self.assertEqual(recovery.group('fixture'),{'id':'fixture'})
 def test_redaction_without_real_secret_collection(self):
  v=details.redact({'password':'synthetic','normal':'token=synthetic; safe','nested':{'cookie':'synthetic','ok':'value'}},[])
  self.assertNotIn('password',v);self.assertNotIn('cookie',v['nested']);self.assertNotIn('synthetic',v['normal'])
 def test_explicit_synthetic_secret_removed(self):self.assertEqual(details.redact('prefix test-placeholder suffix',['test-placeholder']),'prefix [REDACTED] suffix')
 def test_invalid_pattern_rejected_before_io(self):
  with self.assertRaises(ValueError):details.detail('../escape')
if __name__=='__main__':unittest.main()
