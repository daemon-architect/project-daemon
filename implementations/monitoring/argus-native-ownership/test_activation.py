import ast,json,subprocess,unittest
from pathlib import Path
from unittest.mock import patch
source=Path(__file__).with_name('activate_ownership_policy.py').read_text()
class Activation(unittest.TestCase):
 def get_ping(self):
  tree=ast.parse(source);node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='ping');ns={'subprocess':subprocess,'json':json};exec(compile(ast.Module(body=[node],type_ignores=[]),'<ping>','exec'),ns);return ns['ping']
 def test_script_compiles(self):compile(source,'<activation>','exec')
 def test_transient_timeout_is_retryable(self):
  with patch('subprocess.run',side_effect=subprocess.TimeoutExpired('salt',25)):self.assertFalse(self.get_ping()())
 def test_only_true_native_return_accepted(self):
  for payload,expected in [({'argus-01_standalone':True},True),({'argus-01_standalone':False},False),({'different-minion':True},False)]:
   with patch('subprocess.run',return_value=subprocess.CompletedProcess([],0,json.dumps(payload),'')):self.assertEqual(self.get_ping()(),expected)
 def test_non_json_return_is_not_acceptance(self):
  with patch('subprocess.run',return_value=subprocess.CompletedProcess([],1,'not-json','')):self.assertFalse(self.get_ping()())
if __name__=='__main__':unittest.main()
