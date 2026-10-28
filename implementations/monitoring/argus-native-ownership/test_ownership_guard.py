import stat,unittest,types
from ownership_guard import directory_repair_required
class Guard(unittest.TestCase):
 def meta(self,uid,gid,mode=stat.S_IFDIR|0o555):return types.SimpleNamespace(st_uid=uid,st_gid=gid,st_mode=mode)
 def test_root_parent_is_noop(self):self.assertFalse(directory_repair_required(self.meta(0,0)))
 def test_service_owned_parent_needs_repair(self):self.assertTrue(directory_repair_required(self.meta(947,939)))
 def test_group_drift_needs_repair(self):self.assertTrue(directory_repair_required(self.meta(0,939)))
 def test_symlink_or_file_parent_refused(self):
  for mode in [stat.S_IFLNK|0o777,stat.S_IFREG|0o555]:
   with self.assertRaises(ValueError):directory_repair_required(self.meta(947,939,mode))
if __name__=='__main__':unittest.main()
