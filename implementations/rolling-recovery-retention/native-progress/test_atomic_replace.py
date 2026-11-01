import importlib.util,pathlib,tempfile,unittest,hashlib
s=importlib.util.spec_from_file_location('atomic_source',pathlib.Path(__file__).with_name('atomic_replace.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class AtomicSource(unittest.TestCase):
 def fixture(self):
  d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);p=pathlib.Path(d.name)/'installed.py';p.write_bytes(b'print(1)\n');p.chmod(0o640);return p,hashlib.sha256(p.read_bytes()).hexdigest()
 def test_drift_does_not_write(self):
  p,h=self.fixture()
  with self.assertRaises(ValueError):m.replace(b'print(2)\n',p,'0'*64)
  self.assertEqual(p.read_bytes(),b'print(1)\n')
 def test_syntax_error_does_not_write(self):
  p,h=self.fixture()
  with self.assertRaises(SyntaxError):m.replace(b'invalid (',p,h)
  self.assertEqual(p.read_bytes(),b'print(1)\n')
 def test_checkpoint_and_mode_preserved(self):
  p,h=self.fixture();st=p.stat();r=m.replace(b'print(2)\n',p,h);self.assertEqual(p.read_bytes(),b'print(2)\n');self.assertEqual(p.stat().st_mode&0o777,0o640);self.assertEqual((p.stat().st_uid,p.stat().st_gid),(st.st_uid,st.st_gid));self.assertEqual((pathlib.Path(r['checkpoint'])/'before.py').read_bytes(),b'print(1)\n')
if __name__=='__main__':unittest.main()
