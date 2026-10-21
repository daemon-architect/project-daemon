import importlib.util,pathlib,tempfile,time,os,unittest
from unittest.mock import patch
spec=importlib.util.spec_from_file_location('replica',pathlib.Path(__file__).with_name('critical_replica.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class FreshnessTests(unittest.TestCase):
 def check(self,root_hours,daily_hours,log=True,free=100*1024**3):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)
   for vm,age in [(500,root_hours),(501,daily_hours)]:
    f=p/('vzdump-qemu-'+str(vm)+'-test.vma.zst');f.write_bytes(b'test');os.utime(f,(time.time()-age*3600,)*2)
    if log:f.with_suffix('').with_suffix('.log').write_text('Finished Backup of VM '+str(vm))
   stat=type('Stat',(),{'f_blocks':200*1024**3,'f_frsize':1,'f_bavail':free})()
   with patch.object(m,'SOURCE',p),patch.object(m,'DEST',p),patch.object(m,'VMIDS',(500,501)),patch.object(m.os.path,'ismount',return_value=True),patch.object(m.os,'statvfs',return_value=stat):return m.select_sources()
 def test_monthly_root_daily_active(self):self.assertEqual(len(self.check(31*24,24)[0]),2)
 def test_expired_monthly(self):
  with self.assertRaises(AssertionError):self.check(36*24,24)
 def test_expired_daily(self):
  with self.assertRaises(AssertionError):self.check(24,49)
 def test_missing_completion_log(self):
  with self.assertRaises(AssertionError):self.check(24,24,False)
 def test_reserve_enforced(self):
  with self.assertRaises(AssertionError):self.check(24,24,free=1024)
if __name__=='__main__':unittest.main()
