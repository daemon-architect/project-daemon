import unittest,time,pathlib,tempfile,os
from cached_review import validate_reference,partition,protected,Review
class Reference(unittest.TestCase):
 def setUp(self):self.now=time.time();self.s={'app':'Prowlarr','version_components':[2,7,0,5723],'observed_at':self.now-10,'publisher_sha256':'a'*64,'reference_antivirus_passed':True,'baseline_changed':False}
 def check(self):return validate_reference(self.s,'Prowlarr','2.7.0.5723',self.now)
 def test_recent_exact_reference(self):self.assertEqual(self.check(),'a'*64)
 def test_stale_future_and_invalid_clock(self):
  for stamp in [self.now-48*3600-1,self.now+1,float('nan'),True,None]:
   self.s['observed_at']=stamp
   with self.assertRaises(Review):self.check()
 def test_other_version_is_not_substituted(self):
  self.s['version_components']=[2,7,0,5724]
  with self.assertRaises(Review):self.check()
 def test_missing_or_numeric_scan_proof_rejected(self):
  for proof in [None,False,1]:
   self.s['reference_antivirus_passed']=proof
   with self.assertRaises(Review):self.check()
 def test_wrong_identity_digest_or_changed_baseline(self):
  for key,value in [('app','Radarr'),('publisher_sha256','../archive'),('baseline_changed',True)]:
   s=dict(self.s);s[key]=value
   with self.assertRaises(Review):validate_reference(s,'Prowlarr','2.7.0.5723',self.now)
class Files(unittest.TestCase):
 def row(self,path,state='matches'):return {'relative_path':path,'state':state}
 def test_complete_match(self):self.assertEqual(partition('Prowlarr',[self.row('Prowlarr.dll')])['state'],'all_files_match_reference')
 def test_missing_updater_never_becomes_complete_match(self):
  v=partition('Prowlarr',[self.row('Prowlarr.dll'),self.row('Prowlarr.Update/Updater.dll','missing')]);self.assertEqual(v['state'],'runtime_matches_updater_review');self.assertFalse(v['baseline_accepted'])
 def test_missing_runtime_stays_review(self):self.assertEqual(partition('Prowlarr',[self.row('Prowlarr.dll','missing')])['state'],'review_required')
 def test_any_different_unreadable_or_unexpected_stays_review(self):
  for state in ['different','unreadable','unexpected']:self.assertEqual(partition('Prowlarr',[self.row('Prowlarr.dll'),self.row('Prowlarr.Update/Updater.dll',state)])['state'],'review_required')
 def test_traversal_duplicate_and_unknown_state_rejected(self):
  for rows in [[self.row('../x')],[self.row('/x')],[self.row('x//y')],[self.row('x'),self.row('x')],[self.row('x','clean')]]:
   with self.assertRaises(Review):partition('Prowlarr',rows)
 def test_empty_result_cannot_verify(self):
  with self.assertRaises(Review):partition('Prowlarr',[])
class Protected(unittest.TestCase):
 def test_regular_read_and_reject_writable_symlink_and_size(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=pathlib.Path(tmp)/'reference';p.write_bytes(b'benign');p.chmod(0o600);self.assertEqual(protected(p,16,os.geteuid()),b'benign')
   with self.assertRaises(Review):protected(p,1,os.geteuid())
   q=p.with_name('link');q.symlink_to(p)
   with self.assertRaises(OSError):protected(q,16,os.geteuid())
   p.chmod(0o666)
   with self.assertRaises(Review):protected(p,16,os.geteuid())
if __name__=='__main__':unittest.main()
