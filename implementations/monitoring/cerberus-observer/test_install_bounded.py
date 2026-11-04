import hashlib
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import install_bounded as i

class Placement(unittest.TestCase):
 def test_nonroot_refused_before_profile_or_source_reads(self):
  with patch.object(i.os,'geteuid',return_value=1000),patch.object(i.render,'protected_read') as read:
   with self.assertRaises(PermissionError):i.install('/missing')
   read.assert_not_called()
 def test_unknown_existing_source_is_not_overwritten(self):
  with self.assertRaises(ValueError):i.classify(b'unknown installed',b'candidate')
 def test_already_matching_source_is_no_change(self):self.assertFalse(i.classify(b'matching',b'matching'))
 def test_exact_reviewed_old_source_is_required(self):
  old=b'reviewed fixture'
  with patch.object(i,'BEFORE',hashlib.sha256(old).hexdigest()):self.assertTrue(i.classify(old,b'candidate'))
 def test_failed_fsync_keeps_original(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'worker';p.write_bytes(b'original')
   with patch.object(i.os,'fchown'),patch.object(i.os,'fsync',side_effect=OSError),self.assertRaises(OSError):i.atomic(p,b'candidate',0o700,0,0)
   self.assertEqual(p.read_bytes(),b'original');self.assertEqual(len(list(Path(tmp).iterdir())),1)
 def test_successful_atomic_placement_has_required_mode(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'worker';p.write_bytes(b'original')
   with patch.object(i.os,'fchown'):i.atomic(p,b'candidate',0o700,0,0)
   self.assertEqual(p.read_bytes(),b'candidate');self.assertEqual(p.stat().st_mode&0o777,0o700);self.assertEqual(len(list(Path(tmp).iterdir())),1)

if __name__=='__main__':unittest.main()
