import unittest
from monitoring_metrics import metrics,NAMES
class Metrics(unittest.TestCase):
 def sample(self):return {'available':True,'observed_at':1000,'checks':[{'name':n,'state':'healthy'} for n in NAMES]}
 def test_valid(self):self.assertIn('daemon_monitoring_supervisor_attention 0',metrics(self.sample()))
 def test_missing(self):self.assertIn('daemon_monitoring_supervisor_available 0',metrics({}))
 def test_partial(self):
  d=self.sample();d['checks'].pop();self.assertIn('daemon_monitoring_supervisor_available 0',metrics(d))
 def test_failure(self):
  d=self.sample();d['checks'][0]['state']='attention';self.assertIn('daemon_monitoring_supervisor_attention 1',metrics(d))
 def test_expected_offline_distinct(self):
  d=self.sample();n=d['checks'][0]['name'];d['checks'][0]['state']='expected_offline';m=metrics(d);self.assertIn('daemon_monitoring_supervisor_attention 0',m);self.assertIn(f'daemon_monitoring_source_healthy{{source="{n}"}} 0',m)
 def test_invalid_stamp(self):
  d=self.sample();d['observed_at']=float('nan');self.assertIn('daemon_monitoring_supervisor_available 0',metrics(d))
if __name__=='__main__':unittest.main()
