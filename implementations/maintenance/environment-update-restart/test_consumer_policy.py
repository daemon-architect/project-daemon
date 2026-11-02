import unittest
from consumer_policy import active_consumers,CLIENTS
class Consumers(unittest.TestCase):
 def test_only_active_sab_is_selected(self):
  values={CLIENTS[0]:dict(LoadState='loaded',ActiveState='inactive'),CLIENTS[1]:dict(LoadState='loaded',ActiveState='active')}
  self.assertEqual(active_consumers(values.__getitem__),[CLIENTS[1]])
 def test_both_active(self):self.assertEqual(active_consumers(lambda u:dict(LoadState='loaded',ActiveState='active')),list(CLIENTS))
 def test_no_active_does_not_start_any(self):self.assertEqual(active_consumers(lambda u:dict(LoadState='loaded',ActiveState='inactive')),[])
 def test_missing_optional_consumer(self):self.assertEqual(active_consumers(lambda u:dict(LoadState='not-found',ActiveState='inactive')),[])
 def test_failed_consumer_is_not_ignored(self):
  with self.assertRaises(RuntimeError):active_consumers(lambda u:dict(LoadState='loaded',ActiveState='failed'))
 def test_transition_is_not_ignored(self):
  with self.assertRaises(RuntimeError):active_consumers(lambda u:dict(LoadState='loaded',ActiveState='activating'))
 def test_unknown_unit_is_not_ignored(self):
  with self.assertRaises(RuntimeError):active_consumers(lambda u:dict(LoadState='error',ActiveState='inactive'))
if __name__=='__main__':unittest.main()
