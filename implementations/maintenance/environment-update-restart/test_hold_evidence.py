import ast,json,pathlib,types,unittest
D=pathlib.Path(__file__).parent
s=(D/'host_maintenance.py').read_text();tree=ast.parse(s);source=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='HOLD' for x in n.targets));function=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='confirmed_denial')
class Proof:
 def __init__(self):self.value={'name':'Media Download','observed_at':990,'guard_denies':True,'transaction_idle':True};self.uid=0;self.mode=0o100600;self.symlink=False
 def __truediv__(self,_):return self
 def lstat(self):return types.SimpleNamespace(st_uid=self.uid,st_mode=self.mode,st_size=200)
 def is_file(self):return True
 def is_symlink(self):return self.symlink
 def read_text(self):return json.dumps(self.value)
class Tests(unittest.TestCase):
 def setUp(self):
  self.p=Proof();ns={'root':types.SimpleNamespace(parent=self.p),'json':json,'time':types.SimpleNamespace(time=lambda:1000)};exec(compile(ast.Module(body=[function],type_ignores=[]),'hold-contract','exec'),ns);self.f=ns['confirmed_denial'];self.h={'name':'Media Download','permit':None,'state':'unavailable'}
 def test_explicit_denial_is_accepted(self):self.assertTrue(self.f({'permit':False}))
 def test_true_permission_is_never_accepted(self):self.assertFalse(self.f({'permit':True}))
 def test_unknown_requires_exact_host_and_unavailable_state(self):
  for fields in [{'name':'other'},{'state':'held'}]:self.assertFalse(self.f(self.h|fields))
 def test_fresh_console_denial_and_idle_transaction_are_accepted(self):self.assertTrue(self.f(self.h))
 def test_stale_wrong_host_active_or_allowed_proof_is_rejected(self):
  for fields in [{'observed_at':0},{'observed_at':1100},{'name':'other'},{'guard_denies':False},{'transaction_idle':False}]:
   self.p.value={'name':'Media Download','observed_at':990,'guard_denies':True,'transaction_idle':True}|fields;self.assertFalse(self.f(self.h))
 def test_unsafe_owner_mode_or_link_is_rejected(self):
  for name,value in [('uid',1000),('mode',0o100644),('symlink',True)]:
   old=getattr(self.p,name);setattr(self.p,name,value)
   with self.assertRaises(AssertionError):self.f(self.h)
   setattr(self.p,name,old)
if __name__=='__main__':unittest.main()
