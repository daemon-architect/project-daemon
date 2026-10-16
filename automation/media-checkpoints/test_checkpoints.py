import os, importlib.util, pathlib, tempfile, unittest, time, hashlib
from unittest.mock import patch
spec=importlib.util.spec_from_file_location('worker',pathlib.Path(__file__).with_name('import.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Checkpoints(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.p=pathlib.Path(self.t.name)/'sample.mp4';self.p.write_bytes(b'test payload');self.sha=m.digest(self.p);self.saved={'sha256':self.sha,'identity':m.scan_identity(self.p)};m.BATCH_DEADLINE=float('inf');self.report={}
 def tearDown(self):self.t.cleanup()
 def check(self):return m.reusable_copy(self.p,self.sha,len(b'test payload'),self.saved,self.report)
 def drift(self):self.saved['identity'][4]-=1000
 def test_unchanged_fast_path(self):
  with patch.object(m,'digest',side_effect=AssertionError('must use verified checkpoint')):self.assertTrue(self.check())
 def test_metadata_drift_requires_full_hash(self):
  self.drift()
  with patch.object(m,'digest',wraps=m.digest) as f:self.assertTrue(self.check());f.assert_called_once_with(self.p)
  self.assertEqual(self.report['revalidated_files'],1)
 def test_changed_content_rejected(self):
  self.p.write_bytes(b'evil payload');os.utime(self.p,ns=(0,self.saved['identity'][3]+1000000000));self.assertFalse(self.check())
 def test_unstable_hash_rejected(self):
  self.drift();original=m.digest
  def changed(p):
   sha=original(p);p.write_bytes(b'evil payload');os.utime(p,ns=(0,self.saved['identity'][3]+1000000000));return sha
  with patch.object(m,'digest',side_effect=changed):
   with self.assertRaises(m.FileChanged):self.check()
 def test_budget_defers_without_deleting(self):
  self.drift();m.BATCH_DEADLINE=0
  with self.assertRaises(m.BatchDeferred):self.check()
  self.assertTrue(self.p.exists())
 def test_symlink_rejected(self):
  q=self.p.with_name('other');self.p.rename(q);self.p.symlink_to(q);self.assertFalse(self.check())
 def test_changed_after_hash_cannot_commit(self):
  self.drift();identity=self.check();self.p.write_bytes(b'evil payload');os.utime(self.p,ns=(0,self.saved['identity'][3]+1000000000))
  with self.assertRaises(m.FileChanged):m.record_copy(self.p.with_name('checkpoint'),{},'key','sample.mp4',self.p,self.sha,identity)
 def test_checkpoint_progress_saved(self):
  self.drift();identity=self.check()
  with patch.object(m,'STATE',pathlib.Path(self.t.name)):m.record_copy(self.p.with_name('checkpoint'),{},'key','sample.mp4',self.p,self.sha,identity)
  self.assertTrue(self.p.with_name('copy-progress.json').exists())
if __name__=='__main__':unittest.main()
