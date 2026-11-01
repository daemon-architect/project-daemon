import importlib.util,pathlib,unittest
from unittest.mock import patch
B=pathlib.Path(__file__).parent;s=importlib.util.spec_from_file_location('model_verifier',B/'verify_installed.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class CalendarBoundaryTests(unittest.TestCase):
 def props(self,**extra):return {'ActiveState':'active','UnitFileState':'enabled','NextElapseUSecRealtime':'deadline',**extra}
 def test_due_tick_must_roll_forward_within_bound(self):
  with patch.object(m,'props',return_value=self.props()),patch.object(m.subprocess,'check_output',side_effect=['100','200']),patch.object(m.time,'time',return_value=150),patch.object(m.time,'monotonic',side_effect=[0,0]),patch.object(m.time,'sleep') as sleep:
   self.assertTrue(m.timer_future('timer'));sleep.assert_called_once_with(.2)
 def test_frozen_due_timer_does_not_pass(self):
  with patch.object(m,'props',return_value=self.props()),patch.object(m.subprocess,'check_output',return_value='100'),patch.object(m.time,'time',return_value=150),patch.object(m.time,'monotonic',side_effect=[0,0,13]),patch.object(m.time,'sleep'):
   self.assertFalse(m.timer_future('timer'))
 def test_disabled_timer_never_passes_future_timestamp(self):
  with patch.object(m,'props',return_value=self.props(UnitFileState='disabled')),patch.object(m.time,'monotonic',return_value=0),patch.object(m.subprocess,'check_output') as parse:
   self.assertFalse(m.timer_future('timer'));parse.assert_not_called()
 def test_missing_deadline_during_current_tick_can_advance(self):
  with patch.object(m,'props',side_effect=[self.props(NextElapseUSecRealtime=''),self.props()]),patch.object(m.subprocess,'check_output',return_value='200'),patch.object(m.time,'time',return_value=150),patch.object(m.time,'monotonic',side_effect=[0,0]),patch.object(m.time,'sleep') as sleep:
   self.assertTrue(m.timer_future('timer'));sleep.assert_called_once_with(.2)
 def test_deadline_missing_forever_fails_at_bound(self):
  with patch.object(m,'props',return_value=self.props(NextElapseUSecRealtime='')),patch.object(m.time,'monotonic',side_effect=[0,0,13]),patch.object(m.time,'sleep'),patch.object(m.subprocess,'check_output') as parse:
   self.assertFalse(m.timer_future('timer'));parse.assert_not_called()
 def test_malformed_nonempty_deadline_fails(self):
  with patch.object(m,'props',return_value=self.props()),patch.object(m.time,'monotonic',return_value=0),patch.object(m.subprocess,'check_output',return_value='bad'):
   self.assertFalse(m.timer_future('timer'))
if __name__=='__main__':unittest.main()
