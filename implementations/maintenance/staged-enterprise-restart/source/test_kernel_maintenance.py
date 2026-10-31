import json,pathlib,tempfile,types,unittest
from unittest.mock import patch
import kernel_maintenance as k
class Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=pathlib.Path(self.tmp.name);self.calls=[];self.policy=[];self.live=set(k.STOP_ORDER)
  self.stack=[]
  for key,value in {'BASE':self.root,'PLAN':self.root/'plan.json','STATUS':self.root/'current.json','boot':lambda:'old','running':lambda:set(self.live),'native_properties':lambda u:{'ActiveState':'active'},'ctrl':self.remote,'command':self.command}.items():
   p=patch.object(k,key,value);p.start();self.addCleanup(p.stop)
  self.uname=patch.object(k.os,'uname',lambda:types.SimpleNamespace(release='old-kernel'));self.uname.start();self.addCleanup(self.uname.stop)
  (self.root/'plan.json').write_text(json.dumps({'boot_id':'old','running_kernel':'old-kernel','required_kernel':'new-kernel','controller':'CONTROLLER_PLACEHOLDER','resume_units':[]}))
 def remote(self,code,payload=None,timeout=150):
  if payload and 'action' in payload:self.policy.append(payload['action'])
  return {'ok':True}
 def command(self,a,timeout=45):
  self.calls.append(a)
  if a[0]=='pvenode':return '[]'
  if a[:2]==['qm','shutdown']:self.live.remove(int(a[2]));return ''
  if a[:2]==['qm','start']:self.live.add(int(a[2]));return ''
  if a[:2]==['qm','status']:return 'status: running' if int(a[2]) in self.live else 'status: stopped'
  return ''
 def test_all_shutdowns_graceful_and_one_host_reboot(self):
  k.restart();shutdowns=[a for a in self.calls if a[:2]==['qm','shutdown']];self.assertEqual(len(shutdowns),11);self.assertTrue(all(a[-2:]==['--forceStop','0'] for a in shutdowns));self.assertEqual(self.calls.count(['systemctl','reboot']),1);self.assertEqual(json.loads(k.STATUS.read_text())['phase'],'HOST_REBOOT_REQUESTED')
 def test_inventory_change_stops_before_actions(self):
  self.live.add(680)
  with self.assertRaises(AssertionError):k.restart()
  self.assertFalse(self.calls);self.assertFalse(self.policy)
 def test_active_task_stops_before_hold(self):
  with patch.object(k,'command',lambda a,timeout=45:'[{"active":true}]'):
   with self.assertRaises(AssertionError):k.restart()
  self.assertFalse(self.policy)
 def test_shutdown_failure_restores_guests_without_reboot(self):
  original=self.command
  def cmd(a,timeout=45):
   if a[:3]==['qm','shutdown','531']:raise RuntimeError('fixture')
   return original(a,timeout)
  with patch.object(k,'command',cmd):
   with self.assertRaises(RuntimeError):k.restart()
  self.assertEqual(self.live,set(k.STOP_ORDER));self.assertNotIn(['systemctl','reboot'],self.calls);self.assertEqual(self.policy,['hold']);self.assertEqual(json.loads(k.STATUS.read_text())['phase'],'ABORTED');self.assertTrue(json.loads(k.STATUS.read_text())['installations_remain_held'])
 def test_prequiesced_guests_are_not_started_or_shutdown_again(self):
  stopped=set(k.STOP_ORDER)-{523,540};self.live-=stopped;plan=json.loads(k.PLAN.read_text());plan['prequiesced_vmids']=sorted(stopped);k.PLAN.write_text(json.dumps(plan));k.restart();self.assertEqual(len([a for a in self.calls if a[:2]==['qm','shutdown']]),2);self.assertIn(['systemctl','reboot'],self.calls)
 def test_prequiesced_guest_running_rejects_before_actions(self):
  plan=json.loads(k.PLAN.read_text());plan['prequiesced_vmids']=[529];k.PLAN.write_text(json.dumps(plan))
  with self.assertRaises(AssertionError):k.restart()
  self.assertFalse(self.policy)
 def test_inventory_uses_native_node_api(self):
  with patch.object(k,'command',lambda args,timeout=45:('[{"vmid":529,"status":"stopped"}]' if args[:4]==['pvesh','get','/nodes/forge-01/qemu','--output-format'] else '[]')):
   self.assertEqual(k.inventory()[0]['node'],'forge-01')
 def test_new_phase_clears_old_errors_but_retains_historical_record(self):
  k.save('ABORTED',error_type='fixture',restore_failures=['policy_release']);k.save('HOLDING_INSTALLATIONS',stopped=[]);current=json.loads(k.STATUS.read_text());self.assertNotIn('error_type',current);self.assertNotIn('restore_failures',current);history=json.loads((self.root/'history.jsonl').read_text().splitlines()[0]);self.assertEqual(history['phase'],'ABORTED');self.assertEqual(history['error_type'],'fixture')
 def test_same_boot_never_repeats_verification(self):k.save('HOST_REBOOT_REQUESTED');k.verify();self.assertFalse(self.policy)
 def test_completed_operation_is_not_replayed(self):k.save('ACTIVATED_AND_VERIFIED');k.verify();self.assertFalse(self.policy)
 def test_wrong_kernel_keeps_installations_held(self):
  k.save('HOST_REBOOT_REQUESTED')
  with patch.object(k,'boot',lambda:'new'):
   with self.assertRaises(RuntimeError):k.verify()
  self.assertFalse(self.policy);self.assertEqual(json.loads(k.STATUS.read_text())['phase'],'BOOT_ACCEPTANCE_FAILED')
 def test_boot_acceptance_precedes_release(self):
  k.save('HOST_REBOOT_REQUESTED')
  with patch.object(k,'boot',lambda:'new'),patch.object(k.os,'uname',lambda:types.SimpleNamespace(release='new-kernel')):k.verify()
  self.assertEqual(self.policy,['release']);self.assertEqual(json.loads(k.STATUS.read_text())['phase'],'ACTIVATED_AND_VERIFIED')
if __name__=='__main__':unittest.main()
