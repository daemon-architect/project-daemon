"""Isolated deployment safety tests. No production paths, network or service actions."""
import json,pathlib,stat,tempfile,unittest
from unittest.mock import patch
import apply_overlay as a
class RollbackTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=pathlib.Path(self.tmp.name);self.cp=self.root/'cp';self.cp.mkdir();self.roots={k:self.root/k for k in ['api','web']}
  self.p=patch.object(a,'ROOTS',self.roots);self.p.start();self.addCleanup(self.p.stop);self.rows={}
  for n in a.ORDER:
   p=a.target(n);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'new');old=None if n=='api/evidence_time.py' else b'old';self.rows[n]={'path':str(p),'before':a.sha(old) if old else None,'after':a.sha(b'new'),'mode':0o640,'uid':p.stat().st_uid,'gid':p.stat().st_gid}
   if old:
    q=self.cp/'original'/n;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(old)
 def test_complete_rollback_restores_original_and_removes_only_new_helper(self):
  a.restore(self.cp,self.rows);self.assertFalse(a.target('api/evidence_time.py').exists())
  for n in a.ORDER[1:]:self.assertEqual(a.target(n).read_bytes(),b'old');self.assertEqual(stat.S_IMODE(a.target(n).stat().st_mode),0o640)
 def test_partial_install_rolls_back_safely(self):
  for n in a.ORDER[3:]:a.target(n).write_bytes(b'old')
  a.restore(self.cp,self.rows,allow_partial=True);self.assertFalse(a.target('api/evidence_time.py').exists());self.assertTrue(all(a.target(n).read_bytes()==b'old' for n in a.ORDER[1:]))
 def test_external_drift_stops_before_any_write(self):
  a.target(a.ORDER[-1]).write_bytes(b'unrelated');before={n:a.target(n).read_bytes() for n in a.ORDER}
  with self.assertRaises(AssertionError):a.restore(self.cp,self.rows)
  self.assertEqual(before,{n:a.target(n).read_bytes() for n in a.ORDER})
 def test_tampered_backup_stops_before_any_write(self):
  (self.cp/'original'/a.ORDER[-1]).write_bytes(b'bad')
  with self.assertRaises(AssertionError):a.restore(self.cp,self.rows)
  self.assertTrue(all(a.target(n).read_bytes()==b'new' for n in a.ORDER))
 def test_unknown_checkpoint_member_refused(self):
  self.rows['api/unrelated.py']={}
  with self.assertRaises(AssertionError):a.restore(self.cp,self.rows)
 def test_redirected_checkpoint_path_refused(self):
  self.rows[a.ORDER[-1]]['path']=str(self.root/'unrelated')
  with self.assertRaises(AssertionError):a.restore(self.cp,self.rows)
 def test_existing_pending_file_not_overwritten(self):
  n=a.ORDER[1];p=a.target(n);tmp=p.with_name(p.name+'.review-pending');tmp.write_bytes(b'pending')
  with self.assertRaises(AssertionError):a.put(p,b'other',self.rows[n])
  self.assertEqual(p.read_bytes(),b'new');self.assertEqual(tmp.read_bytes(),b'pending')
 def test_unexpected_target_refused(self):
  with self.assertRaises(AssertionError):a.target('api/../../unrelated')
if __name__=='__main__':unittest.main()
