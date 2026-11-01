import pathlib,tempfile,unittest
from unittest.mock import patch
import upgrade_existing as u
class FunctionalUpgradeGuards(unittest.TestCase):
 def test_unrecognized_source_set_stops_before_any_service_query(self):
  with patch.object(u.os,'geteuid',return_value=0),patch.object(u,'active') as active:
   with self.assertRaises(AssertionError):u.upgrade({'unknown':'fixture'},pathlib.Path('/unread'))
   active.assert_not_called()
 def test_nonroot_cannot_start_an_existing_role_upgrade(self):
  with patch.object(u.os,'geteuid',return_value=1000),patch.object(u,'active') as active:
   with self.assertRaises(AssertionError):u.upgrade({k:'fixture' for k in ['worker','probe','unit','timer']},pathlib.Path('/unread'))
   active.assert_not_called()
 def test_a_producer_wait_stops_without_a_forced_service_stop(self):
  import types
  with patch.object(u.subprocess,'run',return_value=types.SimpleNamespace(stdout='active')),patch.object(u.time,'monotonic',side_effect=[0,191]),patch.object(u.time,'sleep') as sleep:
   with self.assertRaisesRegex(ValueError,'naturally'):u.idle('unused.service')
   sleep.assert_not_called()
class WriterModeGuards(unittest.TestCase):
 def test_nonroot_cannot_roll_forward_worker(self):
  import upgrade_writer_mode as w
  with patch.object(w.os,'geteuid',return_value=1000),patch.object(w.kit,'payload') as payload:
   with self.assertRaises(AssertionError):w.upgrade()
   payload.assert_not_called()
 def test_unknown_worker_cannot_stop_or_change_a_service(self):
  import upgrade_writer_mode as w,types
  class Target:
   def __str__(self):return '/usr/local/sbin/daemon-functional-assurance'
   def read_bytes(self):return b'foreign_source'
   def is_symlink(self):return False
   def stat(self):return types.SimpleNamespace(st_uid=0,st_mode=0o100755)
  target=Target()
  with patch.object(w.os,'geteuid',return_value=0),patch.object(w,'TARGET',target),patch.object(w.kit,'payload',return_value=[{'destination':str(target),'sha256':'a'*64}]),patch.object(w,'active') as active:
   with self.assertRaisesRegex(AssertionError,'Unknown prior worker'):w.upgrade()
   active.assert_not_called()
 def test_wait_timeout_restores_the_timer_without_replacing_source(self):
  import upgrade_writer_mode as w,types,hashlib
  from unittest.mock import MagicMock
  class Target:
   def __str__(self):return '/usr/local/sbin/daemon-functional-assurance'
   def read_bytes(self):return b'known_first_source'
   def is_symlink(self):return False
   def stat(self):return types.SimpleNamespace(st_uid=0,st_gid=0,st_mode=0o100755)
  target=Target();legacy=MagicMock();legacy.is_symlink.return_value=True;legacy.resolve.return_value=w.kit.STATE/'current.json'
  with patch.object(w.os,'geteuid',return_value=0),patch.object(w,'TARGET',target),patch.object(w,'LEGACY_SHA',hashlib.sha256(target.read_bytes()).hexdigest()),patch.object(w.kit,'payload',return_value=[{'destination':str(target),'sha256':'a'*64}]),patch.object(w.kit,'LEGACY',legacy),patch.object(w,'active',return_value=True),patch.object(w.pathlib.Path,'mkdir'),patch.object(w.shutil,'copy2'),patch.object(w,'idle',side_effect=ValueError('wait timeout')),patch.object(w,'replace') as replace,patch.object(w.kit,'run') as run:
   with self.assertRaisesRegex(ValueError,'wait timeout'):w.upgrade()
   replace.assert_not_called();self.assertEqual(run.call_args_list[0].args,('systemctl','stop',w.kit.TIMER.name));self.assertEqual(run.call_args_list[-1].args,('systemctl','start',w.kit.TIMER.name))
if __name__=='__main__':unittest.main()
