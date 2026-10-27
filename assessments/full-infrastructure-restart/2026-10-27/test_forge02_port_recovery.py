import pathlib,tempfile,unittest,json,datetime
from unittest.mock import patch,MagicMock
from types import SimpleNamespace
import forge02_port_recovery as r
class PortRecovery(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.b=pathlib.Path(self.tmp.name);self.api=MagicMock()
  self.cp={'original_slaves':['ether42','ether41'],'port':'ether41','bond':'bond-forge02','bridge':'VLAN-BRIDGE','temporary_management_vlan':80,'vlan_row_id':'*A','original_vlan_members':{'tagged':['VLAN-BRIDGE','uplink','bond-forge02'],'untagged':['ether37','ether38']}}
  (self.b/'checkpoint.json').write_text(json.dumps(self.cp));(self.b/'hold').touch()
  self.patches=[patch.object(r,'B',self.b),patch.object(r,'CP',self.b/'checkpoint.json'),patch.object(r,'HOLD',self.b/'hold'),patch.object(r,'SWITCH',self.api)]
  for p in self.patches:p.start()
 def tearDown(self):
  for p in reversed(self.patches):p.stop()
  self.tmp.cleanup()
 def test_unexpected_checkpoint_scope_rejected_before_contact(self):
  self.cp['original_slaves']=['uplink'];r.CP.write_text(json.dumps(self.cp))
  for action in [r.restore,r.apply,r.bounce]:
   with self.assertRaises(AssertionError):action()
  self.api.call.assert_not_called();self.api.rows.assert_not_called();self.assertTrue(r.HOLD.exists())
 def test_unexpected_bond_change_rejected_without_mutation(self):
  with patch.object(r,'current',return_value=({'slaves':['other-interface']},[])):
   with self.assertRaises(RuntimeError):r.restore()
  self.api.call.assert_not_called();self.assertTrue(r.HOLD.exists())
 def test_foreign_port_not_removed(self):
  with patch.object(r,'current',return_value=({'slaves':['ether42']},[{'comment':'owned by another operator','bridge':'VLAN-BRIDGE'}])):
   with self.assertRaises(RuntimeError):r.restore()
  self.api.call.assert_not_called();self.assertTrue(r.HOLD.exists())
 def test_restore_preserves_concurrent_unrelated_vlan_addition(self):
  temporary={'tagged':self.cp['original_vlan_members']['tagged']+['new-admin-port','ether41'],'untagged':['ether37','ether38']};restored={'tagged':[x for x in temporary['tagged'] if x!='ether41'],'untagged':['ether37','ether38']}
  port={'comment':r.TAG,'bridge':r.BRIDGE}
  with patch.object(r,'current',side_effect=[({'slaves':['ether42']},[port]),({'slaves':['ether42','ether41']},[])]),patch.object(r,'vlan_members',side_effect=[temporary,restored]):r.restore()
  commands=[x.args[0] for x in self.api.call.call_args_list];self.assertEqual(len(commands),3);self.assertIn('new-admin-port',commands[1]);self.assertNotIn(',ether41',commands[1]);self.assertFalse(r.HOLD.exists());self.assertTrue(json.loads((self.b/'temporary-port-rollback.json').read_text())['original_bond_restored'])
 def test_no_mutation_without_armed_timer(self):
  with patch.object(r,'current',return_value=({'slaves':['ether42','ether41']},[])),patch.object(r.subprocess,'run',return_value=SimpleNamespace(returncode=3)):
   with self.assertRaises(AssertionError):r.apply()
  self.api.call.assert_not_called();self.assertTrue(r.HOLD.exists())
 def test_expired_rollback_deadline_prevents_mutation(self):
  (self.b/'temporary-port-rollback-deadline.json').write_text(json.dumps({'restore_at_utc':(datetime.datetime.now(datetime.timezone.utc)-datetime.timedelta(seconds=1)).isoformat()}))
  with patch.object(r,'current',return_value=({'slaves':['ether42','ether41']},[])),patch.object(r.subprocess,'run',return_value=SimpleNamespace(returncode=0)),patch.object(r,'vlan_members',return_value=self.cp['original_vlan_members']):
   with self.assertRaises(AssertionError):r.apply()
  self.api.call.assert_not_called()
 def test_failed_post_restore_verification_retains_hold(self):
  with patch.object(r,'current',side_effect=[({'slaves':['ether42']},[]),({'slaves':['ether42']},[])]),patch.object(r,'vlan_members',return_value=self.cp['original_vlan_members']):
   with self.assertRaises(AssertionError):r.restore()
  self.assertTrue(r.HOLD.exists());self.assertFalse((self.b/'temporary-port-rollback.json').exists())
 def test_completed_native_retry_performs_no_network_operation(self):
  r.HOLD.unlink();(self.b/'temporary-port-rollback.json').write_text(json.dumps({'original_bond_restored':True}));r.restore();self.api.call.assert_not_called();self.api.rows.assert_not_called()
 def test_delayed_hardware_membership_is_rechecked_before_success(self):
  (self.b/'temporary-port-rollback-deadline.json').write_text(json.dumps({'restore_at_utc':(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(seconds=180)).isoformat()}))
  self.api.rows.side_effect=[[],[{'vlan-ids':[80.0],'current-tagged':['ether41'],'current-untagged':[]}]]
  with patch.object(r,'current',side_effect=[({'slaves':['ether42','ether41']},[]),({'slaves':['ether42']},[{'pvid':1,'comment':r.TAG}])]),patch.object(r.subprocess,'run',return_value=SimpleNamespace(returncode=0)),patch.object(r,'vlan_members',return_value=self.cp['original_vlan_members']),patch.object(r.time,'sleep') as pause:r.apply()
  self.assertEqual(pause.call_count,1);self.assertTrue(json.loads((self.b/'temporary-port-applied.json').read_text())['temporary_tagged_management_access']);self.assertTrue(r.HOLD.exists())
 def test_unverified_administrative_state_retains_hold(self):
  self.cp['original_ethernet_disabled']={'ether41':False,'ether42':False};r.CP.write_text(json.dumps(self.cp))
  good=[{'name':'ether41','disabled':False},{'name':'ether42','disabled':False}];bad=[{'name':'ether41','disabled':True},{'name':'ether42','disabled':False}];self.api.rows.side_effect=[good,good,bad]
  with patch.object(r,'current',return_value=({'slaves':['ether42','ether41']},[])),patch.object(r,'vlan_members',return_value=self.cp['original_vlan_members']):
   with self.assertRaises(AssertionError):r.restore()
  self.assertTrue(r.HOLD.exists());self.assertFalse((self.b/'temporary-port-rollback.json').exists())
 def test_overlapping_preparation_is_refused(self):
  before=r.CP.read_text()
  with self.assertRaises(AssertionError):r.prepare()
  self.api.call.assert_not_called();self.api.rows.assert_not_called();self.assertEqual(r.CP.read_text(),before)
if __name__=='__main__':unittest.main()
