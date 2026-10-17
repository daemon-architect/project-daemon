import pathlib,tempfile,unittest,time,os
from retention import maintain
class Retention(unittest.TestCase):
 def test_only_old_owned_receipts_expire(self):
  with tempfile.TemporaryDirectory() as td:
   root=pathlib.Path(td);old=root/('a'*32+'.json');fresh=root/('b'*32+'.json');other=root/'config.json'
   for p in [old,fresh,other]:p.write_text('{}')
   for p in [old,other]:os.utime(p,(0,0))
   link=root/('c'*32+'.json');link.symlink_to(other)
   self.assertEqual(maintain(root),1);self.assertTrue(fresh.exists());self.assertTrue(other.exists());self.assertTrue(link.is_symlink())
 def test_bounded_audit_preserves_latest_generations(self):
  with tempfile.TemporaryDirectory() as td:
   root=pathlib.Path(td)
   for i in range(6):
    (root/'audit.jsonl').write_text(str(i)*10);maintain(root,audit_bytes=5)
   self.assertEqual((root/'audit.jsonl.1').read_text(),'5'*10)
   self.assertEqual((root/'audit.jsonl.3').read_text(),'3'*10)
   self.assertFalse((root/'audit.jsonl.4').exists())
