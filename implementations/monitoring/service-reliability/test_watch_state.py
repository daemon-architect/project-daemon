import json,os,pathlib,tempfile,unittest
from watch_state import load_previous,save_state
class WatchState(unittest.TestCase):
 def setUp(self):self.t=tempfile.TemporaryDirectory();self.p=pathlib.Path(self.t.name)/'current.json'
 def tearDown(self):self.t.cleanup()
 def value(self):return {'state':'healthy','checked_at':1,'libraries':{'1':{'observed':{'/test/media/item.mkv':[10,20]},'applied':{'/test/media/item.mkv':[10,20]},'stable_since':1}}}
 def write(self,p,b):p.write_bytes(b);p.chmod(0o600)
 def test_empty_current_rebuilds_without_recursive_json_failure(self):
  self.write(self.p,b'');v,reason=load_previous(self.p);self.assertEqual(v,{'libraries':{}});self.assertEqual(reason,'invalid_state_rebuild');self.assertEqual((self.p.parent/'invalid-state.json').read_bytes(),b'')
 def test_corrupt_current_restores_last_good_acknowledgement(self):
  v=self.value();save_state(self.p,v);self.p.unlink();self.write(self.p,b'{');r,reason=load_previous(self.p);self.assertEqual(r,v);self.assertEqual(reason,'invalid_state_last_good')
 def test_failed_current_preserves_good_snapshot(self):
  v=self.value();save_state(self.p,v);save_state(self.p,{**v,'state':'failed','error_type':'HTTPError'});self.assertEqual(json.loads((self.p.parent/'last-good.json').read_text()),v)
 def test_missing_current_uses_good_snapshot(self):
  v=self.value();save_state(self.p,v);self.p.unlink();r,reason=load_previous(self.p);self.assertEqual(r,v);self.assertEqual(reason,'missing_last_good')
 def test_malformed_library_structure_rebuilds(self):
  self.write(self.p,b'{"libraries":{"1":{"observed":[]}}}');v,reason=load_previous(self.p);self.assertEqual(v['libraries'],{});self.assertEqual(reason,'invalid_state_rebuild')
 def test_normal_roundtrip_has_no_recovery_flag(self):
  v=self.value();save_state(self.p,v);self.assertEqual(load_previous(self.p),(v,None))
 def test_symlink_is_rejected(self):
  other=self.p.parent/'other';self.write(other,b'{}');self.p.symlink_to(other)
  with self.assertRaises(OSError):load_previous(self.p)
 def test_writable_by_group_is_rejected(self):
  self.write(self.p,json.dumps(self.value()).encode());self.p.chmod(0o660)
  with self.assertRaises(PermissionError):load_previous(self.p)
 def test_corrupt_backup_does_not_invent_applied_manifest(self):
  self.write(self.p,b'');self.write(self.p.parent/'last-good.json',b'not JSON');v,reason=load_previous(self.p);self.assertEqual(v,{'libraries':{}})
 def test_healthy_snapshot_shares_inode_but_future_failure_is_separate(self):
  v=self.value();save_state(self.p,v);g=self.p.parent/'last-good.json';self.assertEqual(self.p.stat().st_ino,g.stat().st_ino);save_state(self.p,{**v,'state':'failed'});self.assertNotEqual(self.p.stat().st_ino,g.stat().st_ino)
if __name__=='__main__':unittest.main()
