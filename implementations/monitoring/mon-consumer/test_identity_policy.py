import importlib.util,pathlib,unittest
s=importlib.util.spec_from_file_location('identity_policy_test',pathlib.Path(__file__).with_name('identity_policy.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class IdentityTests(unittest.TestCase):
 def test_only_identity(self):
  original='[Service]\nUser=nobody\nGroup=nogroup\nExecStart=/reviewed/worker\nProtectSystem=strict\n';new=m.candidate(original);self.assertEqual(new.replace('User=daemon-alert-syslog\nDynamicUser=yes\n','User=nobody\n').replace('Group=daemon-alert-syslog\n','Group=nogroup\n'),original)
 def test_duplicate(self):
  with self.assertRaises(m.Refuse):m.candidate('User=nobody\nUser=nobody\nGroup=nogroup\n')
 def test_unknown_user(self):
  with self.assertRaises(m.Refuse):m.candidate('User=root\nGroup=nogroup\n')
 def test_existing_dynamic(self):
  with self.assertRaises(m.Refuse):m.candidate('User=nobody\nGroup=nogroup\nDynamicUser=no\n')
 def test_foreign_group(self):
  with self.assertRaises(m.Refuse):m.candidate('User=nobody\nGroup=root\n')
 def test_carriage_return(self):
  with self.assertRaises(m.Refuse):m.candidate('User=nobody\r\nGroup=nogroup\r\n')
if __name__=='__main__':unittest.main()
