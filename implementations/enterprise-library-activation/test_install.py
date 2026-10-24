import pathlib,tempfile,unittest
from unittest.mock import patch
import install_observer as i
import patch_observer as hook
class InstallGuards(unittest.TestCase):
 def test_unknown_owner_rejected(self):
  with self.assertRaises(AssertionError):i.plan(b'unknown source',{})
 def test_unreviewed_existing_helper_rejected(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'helper';p.write_bytes(b'other');owner=('def main():\n'+hook.ANCHOR+'\n  pass\n').encode()
   with patch.object(i,'EXPECTED_BASE',i.digest(owner)):
    with self.assertRaises(AssertionError):i.plan(owner,{p:b'new'})
 def test_hook_preserves_owner_and_repeat_is_noop(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'helper';owner=('def main():\n'+hook.ANCHOR+'\n  pass\n').encode()
   with patch.object(i,'EXPECTED_BASE',i.digest(owner)):
    changed=i.plan(owner,{p:b'new'});self.assertEqual(changed.decode().replace(hook.BLOCK,''),owner.decode())
    p.write_bytes(b'new');self.assertIsNone(i.plan(changed,{p:b'new'}))
    p.write_bytes(b'changed')
    with self.assertRaises(AssertionError):i.plan(changed,{p:b'new'})
 def test_missing_anchor_rejected(self):
  with self.assertRaises(AssertionError):hook.patch('def main(): pass\n')
if __name__=='__main__':unittest.main()
