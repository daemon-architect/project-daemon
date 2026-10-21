import unittest,tempfile,pathlib,importlib.util
from unittest.mock import patch
spec=importlib.util.spec_from_file_location('media',pathlib.Path(__file__).with_name('media_recovery.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class CopyTests(unittest.TestCase):
 def test_verified_copy(self):
  with tempfile.TemporaryDirectory() as d:
   s=pathlib.Path(d)/'source';t=pathlib.Path(d)/'target';s.write_bytes(b'archive-fixture');m.copy(s,t);self.assertEqual(t.read_bytes(),s.read_bytes());self.assertFalse(t.with_name(t.name+'.daemon-partial').exists())
 def test_existing_same_is_preserved(self):
  with tempfile.TemporaryDirectory() as d:
   s=pathlib.Path(d)/'source';t=pathlib.Path(d)/'target';s.write_bytes(b'same');t.write_bytes(b'same');stamp=t.stat().st_mtime_ns;m.copy(s,t);self.assertEqual(stamp,t.stat().st_mtime_ns)
 def test_different_destination_fails(self):
  with tempfile.TemporaryDirectory() as d:
   s=pathlib.Path(d)/'source';t=pathlib.Path(d)/'target';s.write_bytes(b'new');t.write_bytes(b'old')
   with self.assertRaises(AssertionError):m.copy(s,t)
   self.assertEqual(t.read_bytes(),b'old')
 def test_bad_checksum_not_published(self):
  with tempfile.TemporaryDirectory() as d:
   s=pathlib.Path(d)/'source';t=pathlib.Path(d)/'target';s.write_bytes(b'test')
   with patch.object(m,'digest',return_value='invalid'):
    with self.assertRaises(AssertionError):m.copy(s,t)
   self.assertFalse(t.exists());self.assertFalse(t.with_name(t.name+'.daemon-partial').exists())
if __name__=='__main__':unittest.main()
