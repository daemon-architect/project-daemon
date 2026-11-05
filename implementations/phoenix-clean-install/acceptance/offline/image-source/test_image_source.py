import unittest,pathlib,tempfile,json,hashlib,os,types,copy
from verify_image import verify,Invalid
HERE=pathlib.Path(__file__).parent
class ImageSourceTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(dir=HERE);self.root=pathlib.Path(self.tmp.name);self.path=self.root/'image.qcow2';self.path.write_bytes(b'approved-fixture');self.path.chmod(0o600);self.lock=json.loads((HERE/'image-lock.json').read_text());self.lock.update(size_bytes=self.path.stat().st_size,sha512=hashlib.sha512(self.path.read_bytes()).hexdigest());self.calls=[]
 def tearDown(self):self.tmp.cleanup()
 def runner(self,args,**kw):
  self.calls.append(args);d={'format':'qcow2','virtual-size':1024} if args[1]=='info' else {'check-errors':0,'corruptions':0,'leaks':0};return types.SimpleNamespace(returncode=0,stdout=json.dumps(d))
 def fixture_parent(self,path,uid):
  s=self.root.stat()
  if s.st_uid!=uid or s.st_mode&0o022:raise Invalid('unsafe_image_parent')
 def runverify(self):return verify(self.path,self.lock,self.runner,expected_uid=os.getuid(),parent_checker=self.fixture_parent)
 def test_valid_fixture_has_explicit_limits(self):
  v=self.runverify();self.assertEqual(v['state'],'verified_pinned_image');self.assertFalse(v['independent_signature_verified']);self.assertFalse(v['malware_scan_performed']);self.assertEqual(len(self.calls),2)
 def test_floating_url_rejected(self):
  self.lock['url']=self.lock['url'].replace('20261026-2643/','latest/');self.assertRaises(Invalid,self.runverify)
 def test_nonpublisher_host_rejected(self):
  self.lock['url']=self.lock['url'].replace('cloud.debian.org','example.invalid');self.assertRaises(Invalid,self.runverify)
 def test_digest_mismatch_never_calls_parser(self):
  self.path.write_bytes(b'changed-fixture!');self.assertRaises(Invalid,self.runverify);self.assertFalse(self.calls)
 def test_symlink_refused(self):
  other=self.root/'real';self.path.rename(other);self.path.symlink_to(other);self.assertRaises(OSError,self.runverify)
 def test_writable_image_refused(self):
  self.path.chmod(0o666);self.assertRaises(Invalid,self.runverify)
 def test_writable_parent_refused(self):
  self.root.chmod(0o777);self.assertRaises(Invalid,self.runverify);self.root.chmod(0o700)
 def test_external_backing_refused(self):
  self.runner=lambda *a,**k:types.SimpleNamespace(returncode=0,stdout=json.dumps({'format':'qcow2','virtual-size':1024,'backing-filename':'outside'}));self.assertRaises(Invalid,self.runverify)
 def test_structure_failure_refused(self):
  before=self.runner
  self.runner=lambda args,**kw:before(args,**kw) if args[1]=='info' else types.SimpleNamespace(returncode=2,stdout='{}');self.assertRaises(Invalid,self.runverify)
 def test_change_during_native_check_refused(self):
  before=self.runner
  def mutate(args,**kw):
   result=before(args,**kw)
   if args[1]=='check':self.path.write_bytes(b'changed-during-check')
   return result
  self.runner=mutate;self.assertRaises(Invalid,self.runverify)
 def test_boolean_size_refused(self):
  self.lock['size_bytes']=True;self.assertRaises(Invalid,self.runverify)
 def test_growing_input_is_bounded_before_parser(self):
  from unittest.mock import patch
  real=hashlib.sha512();path=self.path
  class GrowingDigest:
   def update(self,block):
    real.update(block)
    with path.open('ab') as f:f.write(b'growth')
   def hexdigest(self):return real.hexdigest()
  with patch('verify_image.hashlib.sha512',return_value=GrowingDigest()):self.assertRaises(Invalid,self.runverify)
  self.assertFalse(self.calls)
 def test_signature_claim_cannot_be_added(self):
  self.lock['independent_signature_verified']=True;self.assertRaises(Invalid,self.runverify)
if __name__=='__main__':unittest.main()
