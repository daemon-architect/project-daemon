import types,unittest
from apply_library_fix import validate_plan,permitted_origin
class TransactionGuards(unittest.TestCase):
 def test_exact_upgrade(self):validate_plan('Inst libbrotli1 [old] (fixed)\nConf libbrotli1 (fixed)')
 def test_multiarc_name(self):validate_plan('Inst libbrotli1:amd64 [old] (fixed)')
 def test_extra_dependency_rejected(self):
  with self.assertRaises(AssertionError):validate_plan('Inst libbrotli1 [old] (fixed)\nInst ssh [old] (new)')
 def test_removal_rejected(self):
  with self.assertRaises(AssertionError):validate_plan('Inst libbrotli1 [old] (fixed)\nRemv another-package [old]')
 def test_empty_plan_rejected(self):
  with self.assertRaises(AssertionError):validate_plan('')
 def test_duplicate_rejected(self):
  with self.assertRaises(AssertionError):validate_plan('Inst libbrotli1 [old] (fixed)\nInst libbrotli1 [old] (fixed)')
 def test_security_origin_required(self):
  make=lambda t,o,l:types.SimpleNamespace(trusted=t,origin=o,label=l)
  self.assertTrue(permitted_origin([make(True,'Debian','Debian-Security')]))
  for x in [make(False,'Debian','Debian-Security'),make(True,'Debian','Debian'),make(True,'Third-party','Debian-Security')]:self.assertFalse(permitted_origin([x]))
if __name__=='__main__':unittest.main()
