import unittest
from switch_functional_input import plan,OLD,NEW
class FunctionalInput(unittest.TestCase):
 def test_only_declared_input_changes_and_repeat_is_noop(self):
  old={'receipts':{'delivery':OLD,'wazuh':'/existing/wazuh.json'},'media_targets':[{'name':'fixture'}]};new,changed=plan(old);self.assertTrue(changed);self.assertEqual(new['receipts']['delivery'],NEW);self.assertEqual(old['receipts']['delivery'],OLD);self.assertEqual(new['media_targets'],old['media_targets']);self.assertEqual(new['receipts']['wazuh'],old['receipts']['wazuh']);self.assertEqual(plan(new),(new,False))
 def test_unknown_input_stops(self):
  for value in [{},{'receipts':{'delivery':'/unknown'}}]:
   with self.assertRaises(ValueError):plan(value)
if __name__=='__main__':unittest.main()
