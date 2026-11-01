import hashlib,pathlib,types,unittest
from verify_restored_identity import keygen_argv,matches_reference,public_identity
class IdentityProbe(unittest.TestCase):
 def account(self):return types.SimpleNamespace(pw_uid=996,pw_name='phoenix-inventory')
 def test_root_uses_service_context_for_root_owned_group_readable_key(self):self.assertEqual(keygen_argv(pathlib.Path('/protected/key'),self.account(),0),['runuser','-u','phoenix-inventory','--','ssh-keygen','-y','-f','/protected/key'])
 def test_service_uses_its_own_context(self):self.assertEqual(keygen_argv('/protected/key',self.account(),996)[0],'ssh-keygen')
 def test_unrelated_user_is_refused(self):
  with self.assertRaises(PermissionError):keygen_argv('/protected/key',self.account(),1000)
 def test_comments_do_not_change_identity(self):self.assertEqual(public_identity('ssh-ed25519 QUFBQQ== comment'),public_identity('ssh-ed25519 QUFBQQ== another'))
 def test_reference_is_compared_without_returning_material(self):
  line='ssh-ed25519 QUFBQQ==';digest=hashlib.sha256(line.encode()).hexdigest();self.assertTrue(matches_reference(line+' comment',digest));self.assertFalse(matches_reference(line,'0'*64));self.assertIsNone(matches_reference(line,None))
 def test_invalid_reference_is_refused(self):
  with self.assertRaises(ValueError):matches_reference('ssh-ed25519 QUFBQQ==','bad')
if __name__=='__main__':unittest.main()
