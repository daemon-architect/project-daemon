import unittest
from unittest.mock import patch
import guest_activation as g
class GuestGuards(unittest.TestCase):
 def test_current_execution_guest_excluded(self):
  self.assertNotIn(540,g.ORDER);self.assertEqual(len(g.ORDER),len(set(g.ORDER)));self.assertEqual(g.ORDER[-1],523)
 def test_busy_hypervisor_stops(self):
  with patch.object(g,'run',return_value='[{"type":"backup"}]'):
   with self.assertRaises(AssertionError):g.tasks_clear()
 def test_idle_hypervisor_passes(self):
  with patch.object(g,'run',return_value='[]'):g.tasks_clear()
 def test_native_failure_stops(self):
  with patch.object(g.subprocess,'run') as r:
   r.return_value.returncode=1
   with self.assertRaises(AssertionError):g.run(['qm','status','541'])
if __name__=='__main__':unittest.main()
