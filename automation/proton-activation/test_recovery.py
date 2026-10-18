"""Isolated recovery tests: real temporary files, mocked firewall commands only."""
import json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import activation_receiver as receiver
class RecoveryTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.conf=self.root/'wg4.conf';self.conf.write_text('candidate runtime')
  self.root_patch=patch.object(receiver,'ROOT',self.root);self.conf_patch=patch.object(receiver,'CONF',self.conf);self.root_patch.start();self.conf_patch.start()
 def tearDown(self):
  self.conf_patch.stop();self.root_patch.stop();self.tmp.cleanup()
 def transaction(self,name='a'*32,state='pending'):
  d=self.root/name;d.mkdir();(d/'state').write_text(state);(d/'snapshot.json').write_text(json.dumps({'s':{'privkey':'synthetic'},'p':{'pubkey':'synthetic'}}));(d/'generated.conf').write_text('previous generated');(d/'runtime.conf').write_text('previous runtime');return d
 def test_watchdog_pending_restores_exact_wg4_only(self):
  d=self.transaction()
  with patch.object(receiver.time,'sleep') as sleep,patch.object(receiver,'save_settings') as save,patch.object(receiver,'run') as run:
   receiver.watch(d);sleep.assert_called_once_with(150);save.assert_called_once_with({'privkey':'synthetic'},{'pubkey':'synthetic'});run.assert_called_once_with(['/usr/bin/wg','syncconf','wg4',str(d/'runtime.conf')])
  self.assertEqual((d/'state').read_text(),'rolled_back');self.assertEqual(self.conf.read_text(),'previous generated');self.assertEqual(self.conf.stat().st_mode&0o777,0o600)
 def test_watchdog_leaves_completed_transactions_untouched(self):
  for i,state in enumerate(['committed','rolled_back']):
   d=self.transaction(str(i)*32,state)
   with patch.object(receiver.time,'sleep'),patch.object(receiver,'rollback') as rollback:receiver.watch(d);rollback.assert_not_called()
  self.assertEqual(self.conf.read_text(),'candidate runtime')
 def test_recovery_selects_pending_only_and_is_idempotent(self):
  d=self.transaction();self.transaction('b'*32,'committed');self.transaction('c'*32,'rolled_back')
  old=os.umask(0o077)
  try:
   with patch.object(receiver.sys,'argv',['receiver','--recover']),patch.object(receiver,'save_settings') as save,patch.object(receiver,'run') as run:
    receiver.main();receiver.main();self.assertEqual(save.call_count,1);self.assertEqual(run.call_count,1)
  finally:os.umask(old)
  self.assertEqual((d/'state').read_text(),'rolled_back')
 def test_settings_failure_retains_pending_for_recovery(self):
  d=self.transaction()
  with patch.object(receiver,'save_settings',side_effect=RuntimeError()),patch.object(receiver,'run') as run:
   with self.assertRaises(RuntimeError):receiver.rollback(d)
   run.assert_not_called()
  self.assertEqual((d/'state').read_text(),'pending');self.assertEqual(self.conf.read_text(),'candidate runtime')
 def test_runtime_failure_does_not_claim_rollback_complete(self):
  d=self.transaction()
  with patch.object(receiver,'save_settings'),patch.object(receiver,'run',side_effect=RuntimeError()):
   with self.assertRaises(RuntimeError):receiver.rollback(d)
  self.assertEqual((d/'state').read_text(),'pending')
 def test_missing_snapshot_refuses_external_mutation(self):
  d=self.transaction();(d/'snapshot.json').unlink()
  with patch.object(receiver,'save_settings') as save,patch.object(receiver,'run') as run:
   with self.assertRaises(FileNotFoundError):receiver.rollback(d)
   save.assert_not_called();run.assert_not_called()
if __name__=='__main__':unittest.main()
