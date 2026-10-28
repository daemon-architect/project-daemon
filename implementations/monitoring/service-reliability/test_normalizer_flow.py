import pathlib,json,tempfile,unittest,importlib.util
from unittest.mock import patch
sp=importlib.util.spec_from_file_location('normalizer',pathlib.Path(__file__).with_name('argus-normalizer.py'));m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
class Flow(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();b=pathlib.Path(self.t.name);self.patches=[]
  for key,value in {'STATE_DIR':b/'state','OUT_DIR':b/'events','CURSOR':b/'state/cursor.json','CURRENT':b/'state/current.json','EVENTS':b/'events/events.jsonl','ASSET_FILE':b/'assets.json'}.items():self.patches.append(patch.object(m,key,value))
  self.patches.append(patch.object(m,'QUERY_STATS',{}))
  for p in self.patches:p.start()
  m.ASSET_FILE.write_text('{"diagnostic-source":"DiagnosticAsset"}')
 def tearDown(self):
  for p in reversed(self.patches):p.stop()
  self.t.cleanup()
 def fake(self,index,complete=True):
  m.QUERY_STATS[index]={'complete':complete,'returned':1,'total':1 if complete else 30};return [{'_id':'event-1','_index':'test-index','_source':{'@timestamp':'2026-10-28T00:00:00Z','rule':{'name':'Diagnostic test detection'},'source':{'ip':'diagnostic-source'}}}]
 def test_consumer_schema_and_dedup_survive_repeated_cycles(self):
  with patch.object(m,'query',side_effect=self.fake):m.main();m.main()
  rows=[json.loads(x) for x in m.EVENTS.read_text().splitlines()];self.assertEqual(len(rows),1);self.assertEqual(rows[0]['event_type'],'argus-security-detection');self.assertFalse(rows[0]['data']['automatic_execution_allowed']);self.assertEqual(rows[0]['data']['implicated_assets'],['DiagnosticAsset']);self.assertTrue(json.loads(m.CURRENT.read_text())['coverage_complete'])
 def test_cursor_failure_keeps_durable_event_and_unadvanced_cursor(self):
  m.STATE_DIR.mkdir();m.CURSOR.write_text('{"seen":[]}')
  with patch.object(m,'query',side_effect=self.fake),patch.object(m,'atomic_json',side_effect=OSError('simulated cursor write failure')):
   with self.assertRaises(OSError):m.main()
  self.assertEqual(json.loads(m.CURSOR.read_text()),{'seen':[]});self.assertEqual(len(m.EVENTS.read_text().splitlines()),1)
 def test_partial_feed_is_committed_but_not_reported_successful(self):
  with patch.object(m,'query',side_effect=lambda index:self.fake(index,False)):
   with self.assertRaises(SystemExit) as e:m.main()
  self.assertEqual(e.exception.code,2);self.assertFalse(json.loads(m.CURRENT.read_text())['coverage_complete']);self.assertEqual(len(m.EVENTS.read_text().splitlines()),1)
class NativeAdapter(unittest.TestCase):
 def test_close_endpoint_has_exactly_one_uri_slash(self):
  from types import SimpleNamespace
  with patch.object(m.subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout='{"succeeded":true}')) as run:
   m.request('/_pit','DELETE',{'id':'diagnostic-context'})
  self.assertEqual(run.call_args.args[0][1],'_pit');self.assertEqual(run.call_args.args[0][3],'DELETE')
 def test_search_endpoint_is_normalized_without_altering_payload(self):
  from types import SimpleNamespace
  with patch.object(m.subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout='{"hits":{}}')) as run:
   m.request('/_search','POST',{'size':0})
  self.assertEqual(run.call_args.args[0][1],'_search');self.assertEqual(json.loads(run.call_args.args[0][-1]),{'size':0})
if __name__=='__main__':unittest.main()
