import unittest
from coverage_health import evaluate,stamp
class CoverageTests(unittest.TestCase):
 def data(self):return {'available':True,'index_coverage':{'available':True,'observed_at':10000},'endpoint_coverage':{'available':True,'observed_at':10000,'agents':[{'name':'TEST','status':'Active','log_collection':{'available':True,'observed_at':10000,'interval_events':0,'interval_drops':0,'drops':100},'inventory':{'available':True,'last_package_scan':9999}}]},'network_coverage':{'available':True,'observed_at':10000,'sources':[]}}
 def test_missing_index_is_critical(self):
  d=self.data();d.pop('index_coverage');self.assertEqual(evaluate(d,now=10000)['status'],'critical')
 def test_index_age_is_checked(self):
  d=self.data();d['index_coverage']['observed_at']=1;self.assertEqual(evaluate(d,now=10000)['status'],'critical')
 def test_wazuh_timestamp_format(self):self.assertEqual(stamp('2026/10/16 02:08:08'),stamp('2026-10-16T02:08:08Z'))
 def test_timestamp_preserves_offset(self):self.assertEqual(stamp('2026-10-16T04:08:08+02:00'),stamp('2026-10-16T02:08:08Z'))
 def test_quiet_and_historical_drops_are_not_failure(self):self.assertEqual(evaluate(self.data(),now=10000)['issues'],[])
 def test_unchanged_package_dates_are_not_failed_scans(self):
  d=self.data();d['endpoint_coverage']['agents'][0]['inventory']['last_package_scan']=1;self.assertEqual(evaluate(d,now=10000)['issues'],[])
 def test_stale_evidence_is_unavailable(self):self.assertEqual(evaluate(self.data(),now=11000)['status'],'unavailable')
 def test_current_drops_are_critical(self):
  d=self.data();d['endpoint_coverage']['agents'][0]['log_collection']['interval_drops']=2;self.assertEqual(evaluate(d,now=10000)['status'],'critical')
 def test_confirmed_offline_exempt(self):
  d=self.data();d['endpoint_coverage']['agents'][0]['status']='Disconnected';i={'available':True,'observed_at':10000,'guests':[{'name':'TEST','status':'stopped'}]};self.assertEqual(evaluate(d,i,10000)['issues'],[])
 def test_stale_inventory_does_not_exempt(self):
  d=self.data();d['endpoint_coverage']['agents'][0]['status']='Disconnected';i={'available':True,'observed_at':1,'guests':[{'name':'TEST','status':'stopped'}]};self.assertEqual(evaluate(d,i,10000)['status'],'critical')
 def test_missing_forwarded_watch(self):
  d=self.data();d['network_coverage']['sources']=[{'name':'SWITCH','watched_files':0,'last_log_at':10000}];self.assertEqual(evaluate(d,now=10000)['status'],'critical')
if __name__=='__main__':unittest.main()
