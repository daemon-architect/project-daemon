import json,os,pathlib,tempfile,unittest
from unittest.mock import patch
import seerr_overlay as overlay
class OverlayTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.root=pathlib.Path(self.temp.name);self.profiles=self.root/'profiles';self.profiles.mkdir();self.src=self.root/'source';self.src.mkdir();self.p=self.profiles/'v3.5.1';self.p.mkdir(mode=0o700)
  self.meta={'tag':'v3.5.1','source_archive_sha256':'a'*64,'files':{}}
  for name in overlay.FILES:
   raw=(name+' fixture').encode();(self.p/name).write_bytes(raw);(self.p/name).chmod(0o600);self.meta['files'][name]=overlay.sha(raw)
  self.write_manifest();self.patch=patch.multiple(overlay,ROOT=self.profiles,TRUSTED_UID=os.getuid());self.patch.start()
 def tearDown(self):self.patch.stop();self.temp.cleanup()
 def write_manifest(self):
  p=self.p/'manifest.json';p.write_text(json.dumps(self.meta));p.chmod(0o600)
 def test_exact_inputs_apply(self):
  selected=overlay.profile('v3.5.1');result=overlay.apply(self.src,selected,'a'*64,os.getuid(),os.getgid());self.assertTrue(result['source_archive_verified']);self.assertEqual(set(p.name for p in self.src.iterdir()),overlay.FILES)
 def test_unknown_release_uses_no_overlay(self):self.assertIsNone(overlay.profile('v3.5.2'))
 def test_tag_path_rejected(self):
  for tag in ['../v3.5.1','v3.5.1-rc1','V3.5.1']:
   with self.assertRaises(ValueError):overlay.profile(tag)
 def test_changed_archive_rejected_before_write(self):
  with self.assertRaises(ValueError):overlay.apply(self.src,overlay.profile('v3.5.1'),'b'*64,os.getuid(),os.getgid())
  self.assertEqual(list(self.src.iterdir()),[])
 def test_modified_file_rejected(self):
  (self.p/'package.json').write_text('tampered')
  with self.assertRaises(ValueError):overlay.profile('v3.5.1')
 def test_extra_manifest_path_rejected(self):
  self.meta['files']['../../outside']='b'*64;self.write_manifest()
  with self.assertRaises(ValueError):overlay.profile('v3.5.1')
 def test_symlink_profile_rejected(self):
  name=self.p/'package.json';name.unlink();name.symlink_to(self.p/'pnpm-lock.yaml')
  with self.assertRaises(OSError):overlay.profile('v3.5.1')
 def test_writable_profile_rejected(self):
  (self.p/'package.json').chmod(0o666)
  with self.assertRaises(ValueError):overlay.profile('v3.5.1')
 def test_unprivileged_destination_symlink_cannot_overwrite_outside(self):
  outside=self.root/'outside';outside.write_text('preserve');(self.src/'package.json').symlink_to(outside)
  with self.assertRaises(OSError):overlay.apply(self.src,overlay.profile('v3.5.1'),'a'*64,os.getuid(),os.getgid())
  self.assertEqual(outside.read_text(),'preserve')
 def test_source_directory_symlink_rejected(self):
  link=self.root/'link';link.symlink_to(self.src,target_is_directory=True)
  with self.assertRaises(OSError):overlay.apply(link,overlay.profile('v3.5.1'),'a'*64,os.getuid(),os.getgid())
 def test_hardlink_cannot_overwrite_outside(self):
  outside=self.root/'outside';outside.write_text('preserve');os.link(outside,self.src/'package.json')
  with self.assertRaises(ValueError):overlay.apply(self.src,overlay.profile('v3.5.1'),'a'*64,os.getuid(),os.getgid())
  self.assertEqual(outside.read_text(),'preserve')
 def test_staging_path_traversal_rejected(self):
  with self.assertRaises(ValueError):overlay.write_staging(self.src,'../outside',b'invalid',os.getuid(),os.getgid())
if __name__=='__main__':unittest.main()
