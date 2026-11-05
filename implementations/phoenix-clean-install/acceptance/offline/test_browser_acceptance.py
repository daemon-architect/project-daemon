import unittest,time,json,pathlib,tempfile,os
from browser_acceptance import validate_lease,permitted,protected_json,Rejected
HERE=pathlib.Path(__file__).parent
class BrowserBoundaryTests(unittest.TestCase):
 def setUp(self):
  self.now=time.time();self.lease={'run_id':'a'*32,'vmid':9911,'git_commit':'b'*40,'git_archive_sha256':'c'*64,'deadline':self.now+1800}
 def test_owned_finite_lease(self):validate_lease(self.lease,self.now)
 def test_foreign_vm_rejected(self):
  self.lease['vmid']=100;self.assertRaises(Rejected,validate_lease,self.lease,self.now)
 def test_expired_and_unbounded_deadline_rejected(self):
  for n in [self.now,self.now+6000,float('nan'),float('inf'),True]:self.lease['deadline']=n;self.assertRaises(Rejected,validate_lease,self.lease,self.now)
 def test_wrong_source_and_extra_scope_rejected(self):
  self.lease['git_commit']='not-a-commit';self.assertRaises(Rejected,validate_lease,self.lease,self.now);self.lease['git_commit']='b'*40;self.lease['other_vm']=22;self.assertRaises(Rejected,validate_lease,self.lease,self.now)
 def test_only_login_post_allowed(self):
  self.assertTrue(permitted('POST','/api/v1/login',100));self.assertFalse(permitted('POST','/api/v1/tools/run',10));self.assertFalse(permitted('POST','/api/v1/operations',0));self.assertFalse(permitted('DELETE','/api/v1/reminders',0))
 def test_url_and_body_bounds(self):
  for path,size in [('https://example.invalid/',0),('//example.invalid/',0),('/api\r\nHeader:',0),('/api',4097),('/api',True)]:self.assertFalse(permitted('GET',path,size))
 def test_private_input_rejects_symlink(self):
  with tempfile.TemporaryDirectory(dir=HERE) as td:
   root=pathlib.Path(td);p=root/'real';p.write_text('{}');p.chmod(0o600);link=root/'link';link.symlink_to(p);self.assertRaises(OSError,protected_json,link)
 def test_private_input_rejects_weak_mode(self):
  with tempfile.TemporaryDirectory(dir=HERE) as td:
   p=pathlib.Path(td)/'config';p.write_text('{}');p.chmod(0o644);self.assertRaises(Rejected,protected_json,p)
if __name__=='__main__':unittest.main()
