import copy,json,os,pathlib,tempfile,unittest
import seerr_candidate as c
class CandidateReceiptTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=pathlib.Path(self.tmp.name);self.root.chmod(0o700);self.name='v3.5.1-daemon-'+'a'*12
  self.value={'latest':'v3.5.1','reviewed_profile':'a'*64,'artifact':{'files':3,'bytes':100,'tree_sha256':'b'*64,'mutable_by_build_user':False},'candidate_path':'/opt/daemon-seerr/'+self.name,'source_sha256':'c'*64,'node_base_digest':'sha256:'+'d'*64,'build_started_at':1234}
 def tearDown(self):self.tmp.cleanup()
 def test_receipt_survives_replaced_transient_status(self):
  c.store(self.root,self.name,self.value);(self.root/'current.json').write_text('{"state":"checking"}');self.assertEqual(c.load(self.root,self.name),self.value)
 def test_no_unknown_or_secret_fields_are_persisted(self):
  v={**self.value,'unrelated_private_field':'fixture'};c.store(self.root,self.name,v);self.assertEqual(set(c.load(self.root,self.name)),set(c.FIELDS))
 def test_path_traversal_or_wrong_identity_held(self):
  with self.assertRaises(ValueError):c.load(self.root,'../escape')
  v=copy.deepcopy(self.value);v['candidate_path']='/elsewhere'
  with self.assertRaises(ValueError):c.store(self.root,self.name,v)
 def test_unprotected_receipt_held(self):
  c.store(self.root,self.name,self.value);(self.root/'candidates'/(self.name+'.json')).chmod(0o644)
  with self.assertRaises(ValueError):c.load(self.root,self.name)
 def test_symlink_receipt_held(self):
  d=c.directory(self.root);(d/(self.name+'.json')).symlink_to('/etc/passwd')
  with self.assertRaises(OSError):c.load(self.root,self.name)
 def test_malformed_artifact_held(self):
  v=copy.deepcopy(self.value);v['artifact']['mutable_by_build_user']=True
  with self.assertRaises(ValueError):c.store(self.root,self.name,v)
if __name__=='__main__':unittest.main()
