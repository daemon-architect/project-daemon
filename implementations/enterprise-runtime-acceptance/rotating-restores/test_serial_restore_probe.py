import json,stat,types,unittest
from unittest.mock import patch
import serial_restore_probe as s
class SerialCredentialContracts(unittest.TestCase):
 def profile(self):return {'serial_credentials':{'file':'/protected/fixture.json','path':['os','root']}}
 def test_only_root_readable_regular_credentials_are_accepted(self):
  for uid,mode in [(1000,stat.S_IFREG|0o600),(0,stat.S_IFREG|0o640),(0,stat.S_IFLNK|0o777)]:
   with patch.object(s.pathlib.Path,'lstat',return_value=types.SimpleNamespace(st_uid=uid,st_mode=mode,st_size=100)):
    with self.assertRaises(ValueError):s.protected_password(self.profile())
 def test_nested_reference_does_not_require_copying_store(self):
  with patch.object(s.pathlib.Path,'lstat',return_value=types.SimpleNamespace(st_uid=0,st_mode=stat.S_IFREG|0o600,st_size=100)),patch.object(s.pathlib.Path,'read_text',return_value=json.dumps({'os':{'root':'disposable-fixture'}})):
   self.assertEqual(s.protected_password(self.profile()),'disposable-fixture')
 def test_newlines_in_serial_credential_are_rejected(self):
  with patch.object(s.pathlib.Path,'lstat',return_value=types.SimpleNamespace(st_uid=0,st_mode=stat.S_IFREG|0o600,st_size=100)),patch.object(s.pathlib.Path,'read_text',return_value=json.dumps({'os':{'root':'invalid\ncommand'}})):
   with self.assertRaises(ValueError):s.protected_password(self.profile())
 def test_unowned_serial_target_refused_before_opening_terminal(self):
  with patch.object(s.pty,'fork') as fork:
   with self.assertRaises(ValueError):s.inspect({},525,'0'*32,'print(1)')
   fork.assert_not_called()
if __name__=='__main__':unittest.main()
