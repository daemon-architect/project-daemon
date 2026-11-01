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
if __name__=='__main__':unittest.main()
