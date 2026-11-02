import ast,io,json,pathlib,subprocess,sys,tempfile,unittest
from unittest.mock import patch
D=pathlib.Path(__file__).parent;tree=ast.parse((D/'host_maintenance.py').read_text());SOURCE=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='HOLD' for x in n.targets))
class HoldTransaction(unittest.TestCase):
 def setUp(self):
  t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.base=pathlib.Path(t.name);self.root=self.base/'host';self.policy=self.base/'policy.json';self.current=self.base/'current.json';self.policy.write_text(json.dumps({'maintenance_hold':True}));self.current.write_text(json.dumps({'maintenance_hold':True,'hosts':[{'name':'Plex','permit':False}]}));self.source=SOURCE.replace('/var/lib/daemon/environment-update-restart-20261102/host',str(self.root)).replace('/etc/daemon/internet-update-policy.json',str(self.policy)).replace('/opt/daemon/state/phoenix/internet-updates-current.json',str(self.current))
 def call(self):
  with patch('sys.stdin',io.StringIO(json.dumps({'action':'hold'}))),patch('sys.stdout',io.StringIO()):
   try:exec(compile(self.source,'hold-fixture','exec'),{})
   except SystemExit as e:self.assertEqual(e.code,0)
 def test_first_hold_commits_only_after_denial_acceptance(self):
  with patch('subprocess.run') as run:self.call();run.assert_called_once()
  self.assertTrue(json.loads((self.root/'policy-hold.json').read_text())['initial_denial_verified'])
 def test_committed_unchanged_hold_survives_expected_offline_consumers_without_refresh(self):
  with patch('subprocess.run'):self.call()
  before=self.policy.read_bytes();self.current.write_text(json.dumps({'maintenance_hold':True,'hosts':[{'name':'Plex','state':'unavailable','permit':None}]}))
  with patch('subprocess.run',side_effect=AssertionError('Must not refresh stopped consumers')) as run:self.call();run.assert_not_called()
  self.assertEqual(self.policy.read_bytes(),before)
 def test_committed_marker_cannot_hide_policy_drift(self):
  with patch('subprocess.run'):self.call()
  self.policy.write_text(json.dumps({'maintenance_hold':False}))
  with patch('subprocess.run') as run:
   with self.assertRaisesRegex(AssertionError,'Existing hold has changed'):self.call()
   run.assert_not_called()
 def test_uncommitted_record_cannot_skip_initial_denial(self):
  with patch('subprocess.run'):self.call()
  p=self.root/'policy-hold.json';v=json.loads(p.read_text());v.pop('initial_denial_verified');p.write_text(json.dumps(v));self.current.write_text(json.dumps({'maintenance_hold':True,'hosts':[{'name':'Plex','state':'unavailable','permit':None}]}))
  with patch('subprocess.run'):
   with self.assertRaises(AssertionError):self.call()
if __name__=='__main__':unittest.main()
