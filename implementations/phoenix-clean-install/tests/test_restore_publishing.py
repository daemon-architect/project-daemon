import importlib.util,json,pathlib,sys,tempfile,unittest,datetime
from unittest.mock import patch
B=pathlib.Path(__file__).parent.parent/'payload/opt/daemon/phoenix/api';sys.path.insert(0,str(B));s=importlib.util.spec_from_file_location('inventory_restore_writer',B/'infrastructure_inventory.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class RestorePublishing(unittest.TestCase):
 def test_transport_failure_preserves_inventory_but_invalidates_recovery(self):
  with tempfile.TemporaryDirectory() as d:
   root=pathlib.Path(d);snapshot=root/'current.json';snapshot.write_text(json.dumps({'guests':[{'vmid':501}],'observed_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'restore_assurance':{'available':True,'state':'healthy','observed_at':123}}));legacy=root/'legacy-must-not-be-written'
   with patch.object(m,'COLLECTOR_SNAPSHOT',snapshot),patch.object(m,'SNAPSHOT',legacy),patch.object(m,'collect',side_effect=OSError('Controlled unavailable provider')):value=m.publish()
   self.assertEqual(value['guests'],[{'vmid':501}]);self.assertIn('error',value);self.assertEqual(value['status'],'stale');r=json.loads((root/'restore-assurance.json').read_text());self.assertFalse(r['available']);self.assertEqual(r['state'],'unavailable');self.assertNotIn('observed_at',r);self.assertFalse(legacy.exists());self.assertEqual((root/'restore-assurance.json').stat().st_mode&0o777,0o640)
 def test_missing_extension_never_becomes_a_healthy_restore(self):
  with tempfile.TemporaryDirectory() as d:
   root=pathlib.Path(d);payload={'guests':[],'observed_at':datetime.datetime.now(datetime.timezone.utc).isoformat()}
   with patch.object(m,'COLLECTOR_SNAPSHOT',root/'current.json'),patch.object(m,'collect',return_value=payload):value=m.publish()
   self.assertEqual(value['status'],'current');r=json.loads((root/'restore-assurance.json').read_text());self.assertFalse(r['available']);self.assertFalse(r['profiles'])
if __name__=='__main__':unittest.main()
