import importlib.util,json,pathlib,tempfile,unittest
from unittest.mock import patch
spec=importlib.util.spec_from_file_location('installer',pathlib.Path(__file__).with_name('install_verifier.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class InstallerTests(unittest.TestCase):
 def fixture(self):
  d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);b=pathlib.Path(d.name);old=b'print(1)\n';(b/'completion_verifier.py').write_bytes(old);digest=m.hashlib.sha256(old).hexdigest()
  class Client:
   def __init__(self):self.row={'id':1,'enabled':True,'schedule':{'minute':'*/5'},'command':'old-pin-'+digest};self.updates=[];self.reject=False
   def call(self,name,*args):
    if name=='cronjob.query':return [self.row.copy()]
    self.updates.append(args[1]);
    if self.reject and len(self.updates)==1:raise RuntimeError('synthetic update failure')
    self.row.update(args[1]);return self.row
  return b,old,digest,Client()
 def test_changed_source_is_not_overwritten(self):
  b,old,d,c=self.fixture()
  with self.assertRaises(ValueError):m.install(c,b'print(2)\n','0'*64,b)
  self.assertEqual((b/'completion_verifier.py').read_bytes(),old);self.assertFalse(c.updates)
 def test_disabled_schedule_is_not_reenabled(self):
  b,old,d,c=self.fixture();c.row['enabled']=False
  with self.assertRaises(ValueError):m.install(c,b'print(2)\n',d,b)
  self.assertFalse(c.updates)
 def test_checkpoint_and_pin_match_source(self):
  b,old,d,c=self.fixture();new=b'print(2)\n';r=m.install(c,new,d,b);self.assertEqual((b/'completion_verifier.py').read_bytes(),new);self.assertIn(m.hashlib.sha256(new).hexdigest(),c.row['command']);self.assertEqual((b/r['rollback_checkpoint']/'completion_verifier.py').read_bytes(),old);self.assertEqual((b/'completion_verifier.py').stat().st_mode&0o777,0o600)
 def test_partial_pin_failure_rolls_back_both(self):
  b,old,d,c=self.fixture();command=c.row['command'];c.reject=True
  with self.assertRaises(RuntimeError):m.install(c,b'print(2)\n',d,b)
  self.assertEqual((b/'completion_verifier.py').read_bytes(),old);self.assertEqual(c.row['command'],command)
 def test_check_is_read_only(self):
  b,old,d,c=self.fixture();r=m.install(c,old,d,b,check_only=True);self.assertEqual(r['state'],'CHECKED');self.assertFalse(c.updates);self.assertEqual(len(list(b.iterdir())),1)
 def test_check_refuses_undeployed_source(self):
  b,old,d,c=self.fixture()
  with self.assertRaises(ValueError):m.install(c,b'print(2)\n',d,b,check_only=True)
if __name__=='__main__':unittest.main()
