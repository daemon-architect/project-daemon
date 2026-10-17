import importlib.util,pathlib,tempfile,time,json,unittest
s=importlib.util.spec_from_file_location('bridge',pathlib.Path(__file__).with_name('wazuh_bridge.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Bridge(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();m.ROOT=pathlib.Path(self.t.name)/'state';m.LOG=pathlib.Path(self.t.name)/'events';m.ALERTS=pathlib.Path(self.t.name)/'alerts'
 def tearDown(self):self.t.cleanup()
 def run_events(self,events,run='a'*32):return m.main({'id':run,'exercise':'logging','events':events})
 def failures(self,n):return [{'event':'authentication_failure','at':time.time()-i} for i in range(n)]
 def bursts(self):return [json.loads(x) for x in m.LOG.read_text().splitlines() if json.loads(x)['daemon_event']=='authentication_burst']
 def test_three_and_dedup(self):
  events=self.failures(3);self.run_events(events);self.assertEqual(len(self.bursts()),1);self.run_events(events);self.assertEqual(len(self.bursts()),1)
 def test_sessions_do_not_mix(self):
  self.run_events(self.failures(2));self.run_events(self.failures(1),'b'*32);self.assertEqual(self.bursts(),[])
 def test_reset_boundary(self):
  now=time.time();self.run_events([{'event':'authentication_failure','at':now-3},{'event':'authentication_failure','at':now-2},{'event':'reset','at':now-1},{'event':'authentication_failure','at':now}]);self.assertEqual(self.bursts(),[])
 def test_old_events_do_not_correlate(self):
  self.run_events([{'event':'authentication_failure','at':time.time()-90-i} for i in range(3)]);self.assertEqual(self.bursts(),[])
if __name__=='__main__':unittest.main()
