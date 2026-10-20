import unittest
from recovery_refresh_incidents import incidents
class RefreshAlerts(unittest.TestCase):
 def setUp(self):self.r={'available':True,'checked_at':1000,'observed_at':1000,'state':'REPLICATING'}
 def test_running(self):self.assertEqual(incidents(self.r,1000),[])
 def test_failed_or_stale_content(self):
  for s in ['STOP','STOP_CONTENT_CHECK','STOP_CONTENT_HEARTBEAT']:
   self.assertEqual(incidents(dict(self.r,state=s),1000)[0]['status'],'failed')
 def test_missing_observation(self):self.assertEqual(incidents(dict(self.r,available=False),1000)[0]['status'],'failed')
 def test_old_source(self):self.assertEqual(incidents(dict(self.r,observed_at=100),1000)[0]['status'],'failed')
 def test_success_is_not_cutover(self):self.assertEqual(incidents(dict(self.r,state='PASS_SNAPSHOT_IDENTITY'),1000),[])
 def test_not_deployed(self):self.assertEqual(incidents(None,1000),[])
if __name__=='__main__':unittest.main()
