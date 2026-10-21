import unittest
from migration_incidents import incidents
class Tests(unittest.TestCase):
 def data(self):return {'available':True,'observed_at':1000,'migration':{'available':True,'observed_at':1000,'task_state':'RUNNING','pool_healthy':True,'destination_available_bytes':5*1024**4,'encrypted':True,'locked':False,'guard':{'state':'healthy','checked_at':1000},'last_progress_at':1000}}
 def test_healthy(self):self.assertEqual(incidents(self.data(),1000),[])
 def test_failed_task(self):
  d=self.data();d['migration']['task_state']='ERROR';self.assertIn('migration:job',[i['id'] for i in incidents(d,1000)])
 def test_lost_collector(self):self.assertEqual(incidents(self.data(),1200)[0]['id'],'migration:unavailable')
 def test_lost_guard(self):
  d=self.data();d['migration']['guard']['checked_at']=500;self.assertIn('migration:guard',[i['id'] for i in incidents(d,1000)])
 def test_stall(self):
  d=self.data();d['migration']['last_progress_at']=0;self.assertIn('migration:stalled',[i['id'] for i in incidents(d,1000)])
 def test_completed_not_stalled(self):
  d=self.data();d['migration']['task_state']='FINISHED';d['migration']['last_progress_at']=0;self.assertEqual(incidents(d,1000),[])
 def test_metadata_failure_alert(self):
  d=self.data();d['migration']['verification']={'state':'FAIL','observed_at':1000};self.assertIn('migration:verification',[x['id'] for x in incidents(d,1000)])
 def test_metadata_readiness_not_failure(self):
  d=self.data();d['migration']['verification']={'state':'READY_FOR_CONTENT_VERIFICATION','observed_at':1000};self.assertEqual(incidents(d,1000),[])
 def test_scheduled_failure_alert(self):
  d=self.data();d['migration']['verification']={'state':'RECOVERY_METADATA_VERIFIED','observed_at':1000,'scheduled_recovery':{'state':'FAIL'}}
  self.assertIn('migration:scheduled-recovery',[x['id'] for x in incidents(d,1000)])
 def test_first_window_wait_is_not_failure(self):
  d=self.data();d['migration']['verification']={'state':'RECOVERY_METADATA_VERIFIED','observed_at':1000,'scheduled_recovery':{'state':'WAITING_FIRST_WINDOW'}}
  self.assertEqual(incidents(d,1000),[])
if __name__=='__main__':unittest.main()
