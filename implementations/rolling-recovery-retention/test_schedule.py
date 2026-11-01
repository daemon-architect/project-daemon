import importlib.util,json,sys,tempfile,types,unittest
from pathlib import Path
from unittest.mock import patch
from datetime import datetime
from zoneinfo import ZoneInfo
spec=importlib.util.spec_from_file_location('verifier',Path(__file__).with_name('completion_verifier.py'));v=importlib.util.module_from_spec(spec)
with patch.dict(sys.modules,{'truenas_api_client':types.SimpleNamespace(Client=None)}):spec.loader.exec_module(v)
TZ=ZoneInfo('America/New_York')
def at(day=1,hour=1,minute=20,fold=0):return datetime(2026,11,day,hour,minute,tzinfo=TZ,fold=fold).timestamp()
def fixture(now=None):
 now=now or at();tasks=[{'enabled':True,'auto':True,'state':{'state':'FINISHED','datetime':datetime.fromtimestamp(at(day=1,hour=1,minute=10),TZ)}} for _ in range(8)]
 return tasks,{v.TARGET+'unit@auto-2026-10-31_00-00':'1'},['unit'],now
class ScheduleTests(unittest.TestCase):
 def test_active_nightly_window_is_not_failure(self):
  t,s,n,now=fixture();t[0]['state']['state']='RUNNING';r=v.scheduled_check(t,s,n,now);self.assertEqual(r['state'],'IN_PROGRESS');self.assertEqual(r['active_tasks'],1);self.assertEqual(r['missing_snapshots'],0)
 def test_missing_previous_snapshot_still_fails(self):
  t,s,n,now=fixture();t[0]['state']['state']='RUNNING';self.assertEqual(v.scheduled_check(t,{},n,now)['state'],'FAIL')
 def test_disabled_schedule_still_fails(self):
  t,s,n,now=fixture();t[1]['enabled']=False;t[0]['state']['state']='RUNNING';self.assertIn('schedule_disabled',v.scheduled_check(t,s,n,now)['issues'])
 def test_native_error_still_fails(self):
  t,s,n,now=fixture();t[0]['state']['state']='ERROR';self.assertIn('scheduled_task_failed',v.scheduled_check(t,s,n,now)['issues'])
 def test_overdue_active_task_fails(self):
  t,s,n,_=fixture();t[0]['state']['state']='RUNNING';s={v.TARGET+'unit@auto-2026-11-01_00-00':'2'};r=v.scheduled_check(t,s,n,at(hour=2));self.assertEqual(r['state'],'FAIL');self.assertIn('scheduled_task_overdue_or_unverified',r['issues'])
 def test_all_complete_passes_previous_accepted_window(self):
  t,s,n,now=fixture();self.assertEqual(v.scheduled_check(t,s,n,now)['state'],'PASS')
 def test_deadline_requires_new_midnight_snapshot(self):
  t,s,n,_=fixture();self.assertEqual(v.scheduled_check(t,s,n,at(minute=51))['state'],'FAIL');s={v.TARGET+'unit@auto-2026-11-01_00-00':'2'};self.assertEqual(v.scheduled_check(t,s,n,at(minute=51))['state'],'PASS')
 def test_future_native_completion_rejected(self):
  t,s,n,now=fixture();t[0]['state']['datetime']=datetime.fromtimestamp(now+3600,TZ);self.assertEqual(v.scheduled_check(t,s,n,now)['state'],'FAIL')
 def test_stale_native_completion_rejected(self):
  t,s,n,now=fixture();t[0]['state']['datetime']=datetime(2026,10,30,1,10,tzinfo=TZ);self.assertEqual(v.scheduled_check(t,s,n,now)['state'],'FAIL')
 def test_json_datetime_supported(self):
  t,s,n,now=fixture();t[0]['state']['datetime']={'$date':int(t[0]['state']['datetime'].timestamp()*1000)};self.assertEqual(v.scheduled_check(t,s,n,now)['state'],'PASS')
 def test_fall_back_does_not_revert_snapshot_day(self):
  t,s,n,_=fixture();r=v.scheduled_check(t,s,n,at(minute=10,fold=1));self.assertEqual(r['expected_snapshot'],'auto-2026-11-01_00-00');self.assertTrue(r['window_active']);self.assertEqual(r['state'],'FAIL')
 def test_repeated_hour_accepts_only_a_fresh_native_job(self):
  t,s,n,_=fixture();s={v.TARGET+'unit@auto-2026-11-01_00-00':'2'};t[0]['state'].update(state='RUNNING',datetime=datetime.fromtimestamp(at(minute=5,fold=1),TZ));t[0]['job']={'time_started':{'$date':int(at(minute=5,fold=1)*1000)}};r=v.scheduled_check(t,s,n,at(minute=10,fold=1));self.assertEqual(r['state'],'IN_PROGRESS');self.assertTrue(r['completion_deadline_local'].endswith('-05:00'));self.assertEqual(r['expected_snapshot'],'auto-2026-11-01_00-00')
 def test_first_hour_carried_job_remains_overdue(self):
  t,s,n,_=fixture();s={v.TARGET+'unit@auto-2026-11-01_00-00':'2'};t[0]['state'].update(state='RUNNING',datetime=datetime.fromtimestamp(at(minute=5,fold=1),TZ));t[0]['job']={'time_started':{'$date':int(at(minute=5,fold=0)*1000)}};self.assertEqual(v.scheduled_check(t,s,n,at(minute=10,fold=1))['state'],'FAIL')
 def test_repeated_hour_missing_job_start_is_not_accepted(self):
  t,s,n,_=fixture();s={v.TARGET+'unit@auto-2026-11-01_00-00':'2'};t[0]['state'].update(state='RUNNING',datetime=datetime.fromtimestamp(at(minute=5,fold=1),TZ));self.assertEqual(v.scheduled_check(t,s,n,at(minute=10,fold=1))['state'],'FAIL')
 def test_collect_waiting_returns_evidence_not_assertion(self):self.collect_gate('IN_PROGRESS','WAITING_FOR_TRANSFER')
 def test_collect_schedule_failure_returns_evidence(self):self.collect_gate('FAIL','FAIL')
 def collect_gate(self,schedule_state,expected):
  names=['set'+str(i) for i in range(8)];tasks=[{'id':i,'source_datasets':['Datastore00/encrypted/'+n],'target_dataset':v.TARGET+n,'state':{'state':'RUNNING'}} for i,n in enumerate(names)]
  class Client:
   def __init__(self,**kwargs):pass
   def __enter__(self):return self
   def __exit__(self,*a):pass
   def call(self,name,*a):return tasks if name=='replication.query' else [{'healthy':True,'status':'ONLINE'}]
  with tempfile.TemporaryDirectory() as d,patch.object(v,'BASE',Path(d)),patch.object(v,'Client',Client),patch.object(v,'run',return_value=''),patch.object(v,'scheduled_check',return_value={'state':schedule_state,'missing_snapshots':0,'expected_snapshot':'safe'}):
   (Path(d)/'source-verification-manifest.json').write_text(json.dumps({'properties':{},'snapshots':{},'migration_snapshot':'old'}));r=v.collect();self.assertEqual(r['state'],expected);self.assertFalse(r['cutover_approved']);self.assertEqual(len(r['datasets']),8);self.assertEqual(r['scheduled_recovery']['state'],schedule_state)
if __name__=='__main__':unittest.main()
