import pathlib,tempfile,unittest,subprocess,os
from types import SimpleNamespace as R
from unittest.mock import patch
import plex_update as m
class Scan(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.p=pathlib.Path(self.temp.name)/'update.rpm';self.p.write_bytes(b'benign update fixture');self.p.chmod(0o600);self.args=[]
 def clean(self,args,timeout):self.args.append(args);return R(returncode=0,stdout=str(self.p)+': OK\n',stderr='')
 def test_complete_clean_success_has_strict_limits(self):
  out=m.scan_update_artifact('/usr/bin/clamscan',self.p,self.clean);self.assertTrue(out['complete_clean_result']);self.assertIn('--alert-exceeds-max=yes',self.args[0]);self.assertIn('--alert-encrypted=yes',self.args[0]);self.assertEqual(out['bytes'],self.p.stat().st_size)
 def test_zero_exit_without_clean_ack_is_rejected(self):
  with self.assertRaises(m.ScanRejected):m.scan_update_artifact('scanner',self.p,lambda a,timeout:R(returncode=0,stdout='',stderr=''))
 def test_skipped_scan_with_zero_exit_is_rejected(self):
  with self.assertRaises(m.ScanRejected):m.scan_update_artifact('scanner',self.p,lambda a,timeout:R(returncode=0,stdout='file skipped\n'+str(self.p)+': OK',stderr=''))
 def test_warning_with_zero_exit_is_rejected(self):
  with self.assertRaises(m.ScanRejected):m.scan_update_artifact('scanner',self.p,lambda a,timeout:R(returncode=0,stdout=str(self.p)+': OK',stderr='WARNING: database issue'))
 def test_limit_detection_is_rejected(self):
  with self.assertRaises(m.ScanRejected):m.scan_update_artifact('scanner',self.p,lambda a,timeout:R(returncode=1,stdout='Heuristics.Limits.Exceeded FOUND',stderr=''))
 def test_error_exit_is_rejected(self):
  with self.assertRaises(m.ScanRejected):m.scan_update_artifact('scanner',self.p,lambda a,timeout:R(returncode=2,stdout='',stderr='ERROR'))
 def test_timeout_is_rejected(self):
  def slow(a,timeout):raise subprocess.TimeoutExpired(a,timeout)
  with self.assertRaises(m.ScanRejected):m.scan_update_artifact('scanner',self.p,slow)
 def test_mutated_file_is_rejected(self):
  def mutate(a,timeout):self.p.write_bytes(b'modified');return self.clean(a,timeout)
  with self.assertRaises(m.ScanRejected):m.scan_update_artifact('scanner',self.p,mutate)
 def test_replaced_file_is_rejected(self):
  def replace(a,timeout):q=self.p.with_suffix('.new');q.write_bytes(self.p.read_bytes());q.replace(self.p);return self.clean(a,timeout)
  with self.assertRaises(m.ScanRejected):m.scan_update_artifact('scanner',self.p,replace)
 def test_symlink_is_rejected_before_scanner(self):
  q=self.p.with_suffix('.link');q.symlink_to(self.p)
  with self.assertRaises(m.ScanRejected):m.scan_update_artifact('scanner',q,lambda *a,**kw:self.fail('Scanner should not run'))
 def test_hardlink_is_rejected_before_scanner(self):
  os.link(self.p,self.p.with_suffix('.link'))
  with self.assertRaises(m.ScanRejected):m.scan_update_artifact('scanner',self.p,self.clean)
 def test_writable_artifact_is_rejected(self):
  self.p.chmod(0o666)
  with self.assertRaises(m.ScanRejected):m.scan_update_artifact('scanner',self.p,self.clean)
 def test_oversized_file_is_rejected_before_scanner(self):
  with patch.object(m,'MAX_ARTIFACT_BYTES',4):
   with self.assertRaises(m.ScanRejected):m.scan_update_artifact('scanner',self.p,lambda *a,**kw:self.fail('Scanner should not run'))
 def test_nonregular_is_rejected_before_scanner(self):
  with self.assertRaises(m.ScanRejected):m.scan_update_artifact('scanner',self.p.parent,lambda *a,**kw:self.fail('Scanner should not run'))
if __name__=='__main__':unittest.main()
