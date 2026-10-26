import hashlib,pathlib,tempfile,unittest
from integrity_triage import parse_report,digest_matches
class TriageTests(unittest.TestCase):
 def test_sections_not_summary_or_details(self):
  text='  Added entries:\t1\n  Changed entries:\t1\nAdded entries:\nf+++++++++++++++++: /file\nChanged entries:\nf =....: /changed\nDetailed information about changes:\nf+: /ignored'
  self.assertEqual(parse_report(text),{'/file':'added','/changed':'changed'})
 def test_mismatch_fails_closed(self):
  with self.assertRaises(ValueError):parse_report('  Added entries: 2\nAdded entries:\nf+: /one')
 def test_strong_hash_match_and_difference(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'file';p.write_bytes(b'test')
   self.assertEqual(digest_matches(p,hashlib.sha256(b'test').hexdigest(),8),'rpm_content_match')
   self.assertEqual(digest_matches(p,'0'*64,8),'rpm_content_difference')
 def test_symlink_not_followed(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'file';p.symlink_to('/etc/passwd')
   self.assertEqual(digest_matches(p,'',8),'unreadable_or_missing')
 def test_weak_digest_not_accepted(self):self.assertEqual(digest_matches('/unused','',1),'unsupported_digest')
if __name__=='__main__':unittest.main()
