import os,pathlib,tempfile,unittest,stat
from unittest.mock import patch
import seerr_artifact as a
class ArtifactTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.r=pathlib.Path(self.temp.name);self.src=self.r/'source';self.src.mkdir();self.out=self.r/'private';self.out.mkdir(mode=0o700)
 def tearDown(self):self.temp.cleanup()
 def test_content_and_relative_links_preserved_without_write_bits(self):
  (self.src/'node').write_text('fixture');(self.src/'node').chmod(0o777);(self.src/'link').symlink_to('node');p,v=a.seal_export(self.src,self.out,os.getuid());self.assertEqual((p/'link').read_text(),'fixture');self.assertEqual(v['bytes'],7);self.assertEqual((p/'node').stat().st_mode&0o777,0o755)
 def test_absolute_link_rejected(self):
  (self.src/'bad').symlink_to('/etc/passwd')
  with self.assertRaises(ValueError):a.seal_export(self.src,self.out,os.getuid())
  self.assertEqual(list(self.out.iterdir()),[])
 def test_relative_escape_rejected(self):
  (self.src/'bad').symlink_to('../outside')
  with self.assertRaises(ValueError):a.seal_export(self.src,self.out,os.getuid())
 def test_special_file_rejected(self):
  os.mkfifo(self.src/'pipe')
  with self.assertRaises(ValueError):a.seal_export(self.src,self.out,os.getuid())
 def test_wrong_source_owner_rejected(self):
  with self.assertRaises(ValueError):a.seal_export(self.src,self.out,os.getuid()+1)
 def test_public_parent_rejected(self):
  self.out.chmod(0o755)
  with self.assertRaises(ValueError):a.seal_export(self.src,self.out,os.getuid())
 def test_limits_fail_closed(self):
  (self.src/'file').write_bytes(b'1234')
  with patch.object(a,'MAX_FILE',3):
   with self.assertRaises(ValueError):a.seal_export(self.src,self.out,os.getuid())
 def test_source_directory_symlink_rejected(self):
  alias=self.r/'alias';alias.symlink_to(self.src,target_is_directory=True)
  with self.assertRaises(OSError):a.seal_export(alias,self.out,os.getuid())
 def test_private_process_umask_does_not_hide_runtime_directories(self):
  (self.src/'app').mkdir();(self.src/'app/file').write_text('fixture');old=os.umask(0o077)
  try:p,v=a.seal_export(self.src,self.out,os.getuid())
  finally:os.umask(old)
  self.assertEqual((p/'app').stat().st_mode&0o777,0o755)
  self.assertEqual((p/'app/file').stat().st_mode&0o777,0o644)
 def test_reuse_matches_original_content_receipt(self):
  (self.src/'app').mkdir();(self.src/'app/data').write_text('fixture');(self.src/'link').symlink_to('app/data')
  p,v=a.seal_export(self.src,self.out,os.getuid());self.assertEqual(a.inspect_sealed(p),v)
 def test_reuse_detects_content_change(self):
  (self.src/'data').write_text('fixture');p,v=a.seal_export(self.src,self.out,os.getuid());(p/'data').write_text('altered');self.assertNotEqual(a.inspect_sealed(p),v)
 def test_reuse_rejects_writable_artifact(self):
  (self.src/'data').write_text('fixture');p,v=a.seal_export(self.src,self.out,os.getuid());(p/'data').chmod(0o666)
  with self.assertRaises(ValueError):a.inspect_sealed(p)
 def test_reuse_rejects_extra_special_file(self):
  p,v=a.seal_export(self.src,self.out,os.getuid());os.mkfifo(p/'pipe')
  with self.assertRaises(ValueError):a.inspect_sealed(p)
 def test_reuse_rejects_hardlink(self):
  (self.src/'data').write_text('fixture');p,v=a.seal_export(self.src,self.out,os.getuid());os.link(p/'data',p/'second')
  with self.assertRaises(ValueError):a.inspect_sealed(p)
if __name__=='__main__':unittest.main()
