import unittest
from unittest.mock import patch
import install as kit
import upgrade_existing as upgrade
class InstallContract(unittest.TestCase):
 def test_package_payload_is_unique_and_has_no_key_material(self):
  rows=kit.payload();self.assertEqual(len(rows),5);self.assertEqual(len({r['destination'] for r in rows}),5);self.assertTrue(all('PRIVATE KEY' not in (kit.B/r['source']).read_text() for r in rows));self.assertIn('IPAddressDeny=any\n',kit.DENY)
 def test_fresh_command_refuses_nonroot_before_mutation(self):
  with patch.object(kit.os,'geteuid',return_value=1000):
   with self.assertRaises(PermissionError):kit.main()
 def test_baseline_does_not_accept_partial_or_extra_authority(self):
  for value in [{},{'unexpected':'a'*64}]:
   with self.assertRaises(ValueError):upgrade.baseline(value)
 def test_unconfigured_never_claims_a_new_observation(self):
  value=kit.unconfigured();self.assertIs(value['available'],False);self.assertIsNone(value['observed_at']);self.assertEqual(value['hosts'],[])
if __name__=='__main__':unittest.main()
