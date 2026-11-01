import ast,datetime,pathlib,types,unittest
B=pathlib.Path(__file__).parent;SOURCE=B/'service_directory.py' if (B/'service_directory.py').exists() else B/'daemon-service-directory'
class ServiceEvidenceContracts(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  tree=ast.parse(SOURCE.read_text());nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ['observed_epoch','current_inventory','check']];ns={'datetime':datetime};exec(compile(ast.Module(body=nodes,type_ignores=[]),'directory-evidence','exec'),ns);cls.current=staticmethod(ns['current_inventory']);cls.ns=ns
 def row(self,**kw):return {'available':True,'status':'current','observed_at':1000000,**kw}
 def test_current_observation_is_usable(self):self.assertTrue(self.current(self.row(),1000100))
 def test_future_observation_cannot_drive_host_state(self):self.assertFalse(self.current(self.row(observed_at=1000010),1000000))
 def test_stale_observation_cannot_drive_host_state(self):self.assertFalse(self.current(self.row(observed_at=999000),1000000))
 def test_retained_error_cannot_drive_host_state(self):self.assertFalse(self.current(self.row(error='collection failed'),1000000))
 def test_status_flag_is_required(self):self.assertFalse(self.current(self.row(status='stale'),1000000))
 def test_no_observation_is_not_current(self):self.assertFalse(self.current(self.row(observed_at=None),1000000))
 def test_live_iso_timestamp_is_supported(self):self.assertTrue(self.current(self.row(observed_at=datetime.datetime.fromtimestamp(1000000,datetime.timezone.utc).isoformat()),1000100))
 def test_retained_guest_running_state_is_unknown_when_inventory_is_stale(self):
  self.ns.update(now=1000000,guests={501:{'name':'Observed','status':'running'}},fresh=False,media={})
  r=self.ns['check']({'id':'fixture','vmid':501,'host':'Configured','hold':'Maintenance','purpose':'Fixture'})
  self.assertEqual(r['host_state'],'unknown');self.assertEqual(r['host'],'Configured')
 def test_current_guest_identity_is_used_with_a_fresh_observation(self):
  self.ns.update(now=1000000,guests={501:{'name':'Observed','status':'running'}},fresh=True,media={})
  r=self.ns['check']({'id':'fixture','vmid':501,'host':'Configured','hold':'Maintenance','purpose':'Fixture'})
  self.assertEqual(r['host_state'],'running');self.assertEqual(r['host'],'Observed')
if __name__=='__main__':unittest.main()
