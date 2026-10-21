import importlib.util,json,sys,tempfile,types,unittest
from pathlib import Path
from unittest.mock import patch
class Tests(unittest.TestCase):
 def check(self,waiting=False,bad_guid=False,readonly='on',production=False):
  spec=importlib.util.spec_from_file_location('verifier',Path(__file__).with_name('completion_verifier.py'));m=importlib.util.module_from_spec(spec)
  with patch.dict(sys.modules,{'truenas_api_client':types.SimpleNamespace(Client=None)}):spec.loader.exec_module(m)
  names=['BACKUP','MEDIA','TIME_MACHINE_X','VM','ISO','daemon-logs','HOME','DATA'];snap='held';props={k:'same' for k in m.PROPS}
  source={'migration_snapshot':snap,'snapshots':{'Datastore00/'+n+'@held':{'guid':str(i)} for i,n in enumerate(names)},'properties':{'Datastore00/'+n:props for n in names}}
  tasks=[{'source_datasets':[('Datastore00/encrypted/' if production else 'Datastore00/')+n],'target_dataset':m.TARGET+n,'state':{'state':'RUNNING' if waiting and i==0 else 'FINISHED'}} for i,n in enumerate(names)]
  class Client:
   def __init__(self,**kwargs):pass
   def __enter__(self):return self
   def __exit__(self,*a):pass
   def call(self,method,*a):return tasks if method=='replication.query' else [{'healthy':True,'status':'ONLINE'}]
  snapshots='\n'.join(m.TARGET+n+'@held\t'+('wrong' if bad_guid and i==0 else str(i)) for i,n in enumerate(names))
  rows='\n'.join(m.TARGET+n+'\t'+k+'\t'+v for n in names for k,v in {**props,'encryption':'aes-256-gcm','keystatus':'available','readonly':readonly,'receive_resume_token':'-'}.items())
  with tempfile.TemporaryDirectory() as d,patch.object(m,'Client',Client),patch.object(m,'run',side_effect=[snapshots,rows]):
   m.BASE=Path(d);(m.BASE/'source-verification-manifest.json').write_text(json.dumps(source));return m.collect()
 def test_complete_is_not_cutover(self):
  r=self.check();self.assertEqual(r['state'],'READY_FOR_CONTENT_VERIFICATION');self.assertFalse(r['cutover_approved'])
 def test_production_mapping_preserves_baseline_checks(self):self.assertEqual(self.check(production=True)['state'],'RECOVERY_METADATA_VERIFIED')
 def test_production_guid_failure_not_hidden(self):self.assertEqual(self.check(production=True,bad_guid=True)['state'],'FAIL')
 def test_partial_waits(self):self.assertEqual(self.check(waiting=True)['state'],'WAITING_FOR_TRANSFER')
 def test_guid_mismatch_blocks(self):self.assertEqual(self.check(bad_guid=True)['state'],'FAIL')
 def test_writable_destination_blocks(self):self.assertEqual(self.check(readonly='off')['state'],'FAIL')
 def test_scheduled_window_and_missing_snapshot(self):
  from datetime import datetime
  from zoneinfo import ZoneInfo
  spec=importlib.util.spec_from_file_location('schedule_verifier',Path(__file__).with_name('completion_verifier.py'));m=importlib.util.module_from_spec(spec)
  with patch.dict(sys.modules,{'truenas_api_client':types.SimpleNamespace(Client=None)}):spec.loader.exec_module(m)
  tz=ZoneInfo('America/New_York');before=datetime(2026,10,21,1,49,tzinfo=tz).timestamp();after=datetime(2026,10,21,1,51,tzinfo=tz).timestamp()
  tasks=[{'enabled':True,'auto':True,'state':{'state':'FINISHED','datetime':datetime(2026,10,21,1,40,tzinfo=tz)}}]
  snaps={m.TARGET+'ISO@auto-2026-10-21_00-00':'123'}
  self.assertEqual(m.scheduled_check(tasks,snaps,['ISO'],before)['state'],'WAITING_FIRST_WINDOW')
  self.assertEqual(m.scheduled_check(tasks,snaps,['ISO'],after)['state'],'PASS')
  self.assertEqual(m.scheduled_check(tasks,{},['ISO'],after)['state'],'FAIL')
  tasks[0]['state']['datetime']=datetime(2026,10,20,20,0,tzinfo=tz)
  self.assertEqual(m.scheduled_check(tasks,snaps,['ISO'],after)['state'],'FAIL')
  tasks[0]['auto']=False
  self.assertEqual(m.scheduled_check(tasks,snaps,['ISO'],after)['state'],'FAIL')
if __name__=='__main__':unittest.main()
