import time,unittest
from orphan_worker import eligible,GRACE,AGE
class Guards(unittest.TestCase):
 def setUp(self):
  self.now=time.time();self.fp=[1,2,100,int((self.now-AGE-60)*1e9),int((self.now-AGE-60)*1e9),1];self.prior={'identity':self.fp[:],'first_seen':self.now-GRACE-60}
 def test_initial_observation_never_deletes(self):self.assertFalse(eligible(None,self.fp,self.now,self.now))
 def test_stable_unindexed_after_scan(self):self.assertTrue(eligible(self.prior,self.fp,self.now,self.now))
 def test_no_new_scan(self):self.assertFalse(eligible(self.prior,self.fp,self.now,self.prior['first_seen']-1))
 def test_grace(self):self.prior['first_seen']=self.now;self.assertFalse(eligible(self.prior,self.fp,self.now,self.now))
 def test_changed_inode(self):self.fp[1]+=1;self.assertFalse(eligible(self.prior,self.fp,self.now,self.now))
 def test_recent_file(self):self.fp[3]=int(self.now*1e9);self.prior['identity']=self.fp[:];self.assertFalse(eligible(self.prior,self.fp,self.now,self.now))
 def test_hardlinked_file(self):self.fp[5]=2;self.prior['identity']=self.fp[:];self.assertFalse(eligible(self.prior,self.fp,self.now,self.now))

class RemovalIntegration(unittest.TestCase):
 def test_only_confirmed_orphan_removed_and_space_measured(self):
  import orphan_worker as w,tempfile,pathlib,json,io,contextlib
  from unittest.mock import patch
  with tempfile.TemporaryDirectory() as d:
   base=pathlib.Path(d);root=base/'media';lib=root/'Movies';lib.mkdir(parents=True);state=base/'state';state.mkdir()
   orphan=lib/'orphan.mkv';orphan.write_bytes(b'fixture');kept=lib/'indexed.mkv';kept.write_bytes(b'keep')
   now=time.time()+3*86400;fp=w.identity(orphan.stat());key=w.hashlib.sha256(b'Movies/orphan.mkv').hexdigest()
   (state/'candidates.json').write_text(json.dumps({key:{'identity':fp,'first_seen':now-w.GRACE-60}}))
   inventory={'complete':True,'observed_at':now,'indexed':['Movies/indexed.mkv'],'sections':[{'roots':['Movies'],'scanned_at':now}]}
   with patch.object(w,'ROOT',root),patch.object(w,'STATE',state),patch.object(w.time,'time',return_value=now),patch.object(w.os.path,'ismount',return_value=True),patch.object(w,'managed_paths',return_value=set()),patch.object(w,'active_workers',return_value=False),patch.object(w,'open_files',return_value=set()),patch.object(w.sys,'stdin',io.StringIO(json.dumps(inventory))),contextlib.redirect_stdout(io.StringIO()):w.main()
   result=json.loads((state/'current.json').read_text());self.assertEqual(result['removed_files'],1);self.assertFalse(orphan.exists());self.assertTrue(kept.exists());self.assertIn('free_after_bytes',result['storage'][0]);self.assertEqual(result['state'],'healthy')

if __name__=='__main__':unittest.main()
