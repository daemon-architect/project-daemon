"""Recovery progress must not erase genuine failure/freshness findings."""
import importlib.util,pathlib,unittest
p=pathlib.Path(__file__).parent/'payload/usr/local/sbin/migration_incidents.py';spec=importlib.util.spec_from_file_location('recovery_incidents',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class RecoveryWindows(unittest.TestCase):
 def data(self):return {'available':True,'observed_at':1000,'migration':{'available':True,'observed_at':1000,'task_state':'RUNNING','pool_healthy':True,'destination_available_bytes':5*1024**4,'encrypted':True,'locked':False,'guard':{'state':'healthy','checked_at':1000},'last_progress_at':1000,'verification':{'state':'WAITING_FOR_TRANSFER','observed_at':1000,'scheduled_recovery':{'state':'IN_PROGRESS'}}}}
 def test_current_copy_window_is_not_an_incident(self):self.assertEqual(m.incidents(self.data(),1000),[])
 def test_schedule_failure_remains_visible(self):
  d=self.data();d['migration']['verification']['scheduled_recovery']['state']='FAIL';self.assertIn('migration:scheduled-recovery',[x['id'] for x in m.incidents(d,1000)])
 def test_checker_error_category_is_visible(self):
  d=self.data();d['migration']['verification'].update(state='CHECK_FAILED',error_type='AssertionError');r=next(x for x in m.incidents(d,1000) if x['id']=='migration:verification');self.assertIn('AssertionError',r['detail']);self.assertNotIn('Originals are preserved',r['detail'])
if __name__=='__main__':unittest.main()
