import json,unittest
from types import SimpleNamespace as R
from unittest.mock import patch
import enterprise_boot_recovery as m
def result(code=0,out='',err=''):return R(returncode=code,stdout=out,stderr=err)
class EmptyHistory(unittest.TestCase):
 def test_empty_match_requires_readable_boot_journal(self):
  with patch.object(m,'run',side_effect=[result(1),result(out=json.dumps({'MESSAGE':'booted'}))]) as run:
   self.assertEqual(m.administrative_stops(),set());self.assertEqual(run.call_count,2)
 def test_unreadable_journal_holds(self):
  with patch.object(m,'run',side_effect=[result(1),result(1)]):self.assertIsNone(m.administrative_stops())
 def test_permission_error_holds(self):
  with patch.object(m,'run',return_value=result(1,err='permission denied')) as run:self.assertIsNone(m.administrative_stops());self.assertEqual(run.call_count,1)
 def test_empty_readable_probe_holds(self):
  with patch.object(m,'run',side_effect=[result(1),result()]):self.assertIsNone(m.administrative_stops())
 def test_malformed_probe_holds(self):
  with patch.object(m,'run',side_effect=[result(1),result(out='not-json')]):self.assertIsNone(m.administrative_stops())
 def test_non_record_probe_holds(self):
  with patch.object(m,'run',side_effect=[result(1),result(out='{}')]):self.assertIsNone(m.administrative_stops())
 def test_known_stop_is_preserved(self):
  with patch.object(m,'run',return_value=result(out=json.dumps({'MESSAGE':':qmshutdown:529:'}))):self.assertEqual(m.administrative_stops(),{529})
 def test_bounded_history_holds(self):
  with patch.object(m,'run',return_value=result(out='{}\n'*2000)):self.assertIsNone(m.administrative_stops())
if __name__=='__main__':unittest.main()
