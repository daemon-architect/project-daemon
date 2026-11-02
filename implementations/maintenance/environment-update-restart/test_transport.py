import json,types,unittest
from unittest.mock import patch
from transport import Transport
class Tests(unittest.TestCase):
 def setUp(self):
  self.cfg={'connections':{'forge':{'user':'root','address':'HOST_PLACEHOLDER','identity_file':'/protected/key-path'},'ctrl':{'address':'CTRL_PLACEHOLDER','forge_identity_file':'/protected/controller-key','vmid':523}}};self.t=Transport(lambda:self.cfg)
 def test_ssh_pins_identity_and_never_changes_host_key_policy(self):
  with patch('transport.subprocess.run',return_value=types.SimpleNamespace(returncode=0,stdout='{"ok":true}',stderr='')) as run:
   self.assertTrue(self.t.host('forge',"print('read only')")['ok']);args=run.call_args.args[0];self.assertIn('StrictHostKeyChecking=yes',args);self.assertIn('IdentitiesOnly=yes',args);self.assertIn('BatchMode=yes',args);self.assertIn('/protected/key-path',args)
 def test_failed_transport_does_not_expose_remote_stderr(self):
  with patch('transport.subprocess.run',return_value=types.SimpleNamespace(returncode=255,stdout='',stderr='sensitive-response-fixture')):
   with self.assertRaises(RuntimeError) as caught:self.t.host('forge','x')
  self.assertNotIn('sensitive-response-fixture',str(caught.exception))
 def test_oversized_response_is_rejected(self):
  with patch('transport.subprocess.run',return_value=types.SimpleNamespace(returncode=0,stdout='x'*(1024*1024+1),stderr='')):
   with self.assertRaises(RuntimeError):self.t.host('forge','x')
 def test_unsupported_target_has_no_execution_path(self):
  with patch('transport.subprocess.run') as run:
   with self.assertRaises(ValueError):self.t.host('unknown','x')
   run.assert_not_called()
if __name__=='__main__':unittest.main()
