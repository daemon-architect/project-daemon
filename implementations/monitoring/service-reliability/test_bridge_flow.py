import importlib.util,pathlib,tempfile,json,unittest
from unittest.mock import patch
sp=importlib.util.spec_from_file_location('bridge',pathlib.Path(__file__).with_name('argus-bridge.py'));m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
class BridgeFlow(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();b=pathlib.Path(self.tmp.name);self.patches=[]
  for k,v in {'STATE':b/'state.json','CURRENT':b/'current.json','FABRIC':b/'events.jsonl'}.items():self.patches.append(patch.object(m,k,v))
  from contextlib import nullcontext
  self.patches.append(patch.object(m,'journal_lock',side_effect=nullcontext));self.patches.append(patch.object(m,'FETCH_STATUS',{}))
  for p in self.patches:p.start()
 def tearDown(self):
  for p in reversed(self.patches):p.stop()
  self.tmp.cleanup()
 def source(self):return {'event_id':'diagnostic-event','timestamp':'2026-10-28T00:00:00Z','reason':'Diagnostic correlation','data':{'implicated_assets':['DiagnosticAsset'],'evidence':{'index':'test-index','document_id':'diagnostic-doc'}}}
 def test_repeated_delivery_is_deduplicated_and_never_executes(self):
  with patch.object(m,'fetch',return_value=[self.source()]):m.main();m.main()
  rows=[json.loads(x) for x in m.FABRIC.read_text().splitlines()];self.assertEqual(len(rows),1);self.assertFalse(rows[0]['authorization']['automatic_world_mutation_allowed']);self.assertEqual(rows[0]['implicated_assets'],['DiagnosticAsset'])
 def test_durable_append_precedes_checkpoint_failure(self):
  m.STATE.write_text('{"seen":[]}')
  with patch.object(m,'fetch',return_value=[self.source()]),patch.object(m,'atomic',side_effect=OSError('simulated checkpoint failure')):
   with self.assertRaises(OSError):m.main()
  self.assertEqual(json.loads(m.STATE.read_text()),{'seen':[]});self.assertEqual(len(m.FABRIC.read_text().splitlines()),1)
 def test_assetless_event_is_not_assigned_from_rule_text(self):
  v=self.source();v['data']['implicated_assets']=[];v['reason']='DiagnosticAsset mentioned without authoritative mapping'
  with patch.object(m,'fetch',return_value=[v]):m.main()
  self.assertEqual(json.loads(m.FABRIC.read_text())['implicated_assets'],[])
if __name__=='__main__':unittest.main()
