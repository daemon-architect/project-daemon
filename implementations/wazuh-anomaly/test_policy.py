import unittest
from policy import specs,summarize,INDEX
class PolicyTests(unittest.TestCase):
 def test_scope_fixed(self):
  s=specs(['000','003']);self.assertEqual(len(s),2)
  for d in s:self.assertEqual(d['indices'],[INDEX]);self.assertEqual(d['filter_query'],{'terms':{'agent.id':['000','003']}})
 def test_no_empty_scope(self):
  with self.assertRaises(ValueError):specs([])
 def test_duplicate_scope(self):
  with self.assertRaises(ValueError):specs(['001','001'])
 def test_bad_scope(self):
  with self.assertRaises(ValueError):specs(['*'])
 def test_model_budget(self):
  for s in specs(['001']):self.assertLessEqual(len(s['feature_attributes']),3);self.assertEqual(s['detection_interval']['period']['interval'],5)
 def test_missing_results_not_clean(self):self.assertEqual(summarize({}, {'anomaly_detector_job':{'enabled':True}},[],1000)['state'],'initializing')
 def test_disabled_not_healthy(self):self.assertEqual(summarize({'state':'RUNNING'}, {},[],1000)['state'],'stopped')
 def test_stale_not_healthy(self):self.assertEqual(summarize({'state':'RUNNING'},{'anomaly_detector_job':{'enabled':True}},[{'execution_end_time':1000}],5000)['state'],'stale')
 def test_error_not_healthy(self):self.assertEqual(summarize({'error':'failure'},{'anomaly_detector_job':{'enabled':True}},[],1000)['state'],'failed')
 def test_low_confidence_not_alert(self):
  r={'execution_end_time':1000000,'data_end_time':1000000,'anomaly_grade':.9,'confidence':.1};self.assertFalse(summarize({'state':'RUNNING'},{'anomaly_detector_job':{'enabled':True}},[r],1000)['anomalies'])
 def test_recent_high_confidence_alert(self):
  r={'execution_end_time':1000000,'data_end_time':1000000,'anomaly_grade':.9,'confidence':.9};self.assertEqual(len(summarize({'state':'RUNNING'},{'anomaly_detector_job':{'enabled':True}},[r],1000)['anomalies']),1)
 def test_nonfinite_rejected(self):
  r={'data_end_time':1000000,'anomaly_grade':float('nan'),'confidence':.9};self.assertFalse(summarize({'state':'RUNNING'},{'anomaly_detector_job':{'enabled':True}},[r],1000)['anomalies'])
 def test_null_job_is_stopped(self):self.assertEqual(summarize({}, {'anomaly_detector_job':None,'realtime_detection_task':None},[],1000)['state'],'stopped')
 def test_old_confidence_does_not_mask_learning(self):
  rows=[{'data_end_time':1000000,'confidence':.9,'anomaly_grade':0},{'data_end_time':3000000,'confidence':.2,'anomaly_grade':0}]
  self.assertEqual(summarize({'state':'RUNNING'},{'anomaly_detector_job':{'enabled':True}},rows,3000)['state'],'initializing')
 def test_invalid_timestamp_is_not_fresh(self):
  r={'data_end_time':None,'confidence':.9,'anomaly_grade':.9};self.assertFalse(summarize({}, {},[r],1000)['result_fresh'])
 def test_error_row_is_not_alert(self):
  r={'data_end_time':1000000,'confidence':.9,'anomaly_grade':.9,'error':'data failure'};self.assertFalse(summarize({}, {},[r],1000)['anomalies'])
if __name__=='__main__' :unittest.main()
