"""Temporary-state tests; never touches deployed records."""
import json,pathlib,tempfile,unittest
from unittest.mock import patch
import reminders as r
class Records(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=pathlib.Path(self.tmp.name);self.patch=patch.object(r,'ROOT',self.root);self.patch.start()
 def tearDown(self):self.patch.stop();self.tmp.cleanup()
 def add(self,**extra):return r.submit({'action':'add','title':'Synthetic task',**extra})
 def test_empty_state(self):self.assertEqual(r.read()['items'],[])
 def test_persistence_and_permissions(self):
  x=self.add();self.assertEqual(r.read()['items'][0],x);self.assertEqual((self.root/'items.json').stat().st_mode&0o777,0o640)
 def test_complete_reopen(self):
  x=self.add();self.assertEqual(r.submit({'action':'complete','id':x['id']})['status'],'completed');self.assertEqual(r.submit({'action':'reopen','id':x['id']})['status'],'open')
 def test_conflict_preserves_original(self):
  x=self.add()
  with self.assertRaises(ValueError):r.submit({'action':'update','id':x['id'],'title':'changed','expected_updated_at':'stale'})
  self.assertEqual(r.read()['items'][0],x)
 def test_update_is_replacement_not_patch(self):
  x=self.add(notes='original',priority='high');y=r.submit({'action':'update','id':x['id'],'title':'new','expected_updated_at':x['updated_at']});self.assertEqual(y['notes'],'');self.assertEqual(y['priority'],'normal')
 def test_timezone_normalization(self):self.assertEqual(self.add(due_at='2026-10-24T10:00:00-04:00')['due_at'],'2026-10-24T14:00:00+00:00')
 def test_naive_date_rejected(self):
  with self.assertRaises(ValueError):self.add(due_at='2026-10-24T10:00:00')
 def test_bad_fields_rejected(self):
  for change in [{'unknown':'value'},{'priority':'urgent'},{'status':'invalid'},{'title':' '},{'notes':'a'*4001}]:
   with self.subTest(change=list(change)),self.assertRaises(ValueError):self.add(**change)
 def test_missing_target(self):
  with self.assertRaises(ValueError):r.submit({'action':'complete','id':'missing'})
 def test_release_not_written_into_items(self):
  (self.root/'release.json').write_text(json.dumps({'version':'R-test'}));self.add();self.assertEqual(r.read()['release']['version'],'R-test');self.assertNotIn('release',json.loads((self.root/'items.json').read_text()))
 def test_audit_omits_task_content(self):
  self.add(notes='synthetic private content');a=json.loads((self.root/'audit.jsonl').read_text());self.assertEqual(set(a),{'action','id','at','status','priority'});self.assertNotIn('synthetic private content',json.dumps(a))
 def test_corrupt_items_fail_without_overwrite(self):
  (self.root/'items.json').write_text('invalid')
  with self.assertRaises(ValueError):self.add()
  self.assertEqual((self.root/'items.json').read_text(),'invalid')
class Durability(unittest.TestCase):
 setUp=Records.setUp
 tearDown=Records.tearDown
 add=Records.add
 def test_file_and_directory_fsync(self):
  import os
  real=os.fsync
  with patch.object(r.os,'fsync',wraps=real) as sync:self.add()
  self.assertGreaterEqual(sync.call_count,4)
 def test_fsync_failure_before_replace_preserves_state(self):
  original=self.add()
  with patch.object(r.os,'fsync',side_effect=OSError('synthetic failure')):
   with self.assertRaises(OSError):self.add(title='second')
  self.assertEqual(r.read()['items'],[original])
 def test_directory_flush_failure_explains_replacement(self):
  with patch.object(r.os,'fsync',side_effect=[None,OSError('synthetic directory failure')]):
   with self.assertRaisesRegex(ValueError,'Task file replaced'):self.add()
  self.assertEqual(len(r.read()['items']),1)
 def test_symlink_temporary_file_rejected(self):
  target=self.root/'protected';target.write_text('unchanged');(self.root/'items.tmp').symlink_to(target)
  with self.assertRaises(OSError):self.add()
  self.assertEqual(target.read_text(),'unchanged')
 def test_audit_failure_reports_committed_state(self):
  original=pathlib.Path.open
  def opening(path,*args,**kwargs):
   if path.name=='audit.jsonl':raise OSError('synthetic failure')
   return original(path,*args,**kwargs)
  with patch.object(pathlib.Path,'open',opening):
   with self.assertRaisesRegex(ValueError,'Task saved'):self.add()
  self.assertEqual(len(r.read()['items']),1)
if __name__=='__main__':unittest.main()
