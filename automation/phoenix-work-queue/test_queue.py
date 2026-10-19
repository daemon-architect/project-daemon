import tempfile,unittest
from pathlib import Path
import reminders
class QueueTests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.old=reminders.ROOT;reminders.ROOT=Path(self.tmp.name)
 def tearDown(self):reminders.ROOT=self.old;self.tmp.cleanup()
 def test_persistence(self):
  item=reminders.submit({'action':'add','title':'Stage updates','status':'deferred','priority':'high'})
  self.assertEqual(reminders.read()['items'][0]['status'],'deferred')
  changed=reminders.submit({'action':'update','id':item['id'],'title':'Stage updates','status':'next','expected_updated_at':item['updated_at']})
  self.assertEqual(changed['status'],'next')
  self.assertEqual(len((reminders.ROOT/'audit.jsonl').read_text().splitlines()),2)
 def test_conflict(self):
  item=reminders.submit({'action':'add','title':'Task'})
  with self.assertRaises(ValueError):reminders.submit({'action':'update','id':item['id'],'title':'Other','expected_updated_at':'old'})
  self.assertEqual(reminders.read()['items'][0]['title'],'Task')
 def test_validation(self):
  for fields in [{'status':'execute'},{'priority':'urgent'},{'title':''},{'due_at':'tomorrow'},{'command':'reboot'}]:
   with self.assertRaises(ValueError):reminders.submit({'action':'add','title':'Task',**fields})
 def test_compatibility(self):
  item=reminders.submit({'action':'add','title':'Old client'})
  reminders.submit({'action':'complete','id':item['id']});self.assertEqual(reminders.read()['items'][0]['status'],'completed')
  reminders.submit({'action':'reopen','id':item['id']});self.assertEqual(reminders.read()['items'][0]['status'],'open')
if __name__=='__main__':unittest.main()
