"""Isolated protocol tests; no real socket, unit start or media operation."""
import contextlib,importlib.util,io,json,pathlib,struct,sys,types,unittest
from unittest.mock import patch,Mock
import staging_client,operation_audit
ROOT=pathlib.Path(__file__).parent
class Socket:
 def __init__(self,chunks=(),uid=999):self.chunks=list(chunks);self.uid=uid;self.sent=[]
 def __enter__(self):return self
 def __exit__(self,*a):pass
 def settimeout(self,t):self.timeout=t
 def connect(self,p):self.path=p
 def sendall(self,b):self.sent.append(b)
 def recv(self,n):return self.chunks.pop(0) if self.chunks else b''
 def getsockopt(self,*a):return struct.pack('3i',123,self.uid,999)
class Done(Exception):pass
class Protocol(unittest.TestCase):
 def client(self,chunks,action='encrypted'):
  s=Socket(chunks)
  with patch.object(staging_client.socket,'socket',return_value=s):v=staging_client.request(action)
  return v,s
 def test_client_success(self):
  v,s=self.client([b'{"accepted":',b'true}\n']);self.assertTrue(v['accepted']);self.assertEqual(s.timeout,30);self.assertEqual(s.path,'/run/phoenix-staging.sock');self.assertEqual(json.loads(s.sent[0]),{'action':'encrypted'})
 def test_invalid_client_action(self):
  with self.assertRaises(ValueError):self.client([],action='arbitrary')
 def test_closed_client_connection(self):
  with self.assertRaises(RuntimeError):self.client([])
 def test_client_response_limit(self):
  with self.assertRaises(RuntimeError):self.client([b'x'*8193])
 def test_validation_and_unavailable_errors(self):
  for kind,exc in [('validation',ValueError),('unavailable',RuntimeError)]:
   with self.subTest(kind=kind),self.assertRaises(exc):self.client([json.dumps({'kind':kind,'error':'bounded message'}).encode()+b'\n'])
 def broker(self,request,uid=999):
  staging=types.ModuleType('staging_action');staging.start=Mock(return_value={'accepted':True})
  cleanup=types.ModuleType('encrypted_cleanup_action');cleanup.start=Mock(return_value={'accepted':True})
  with patch.dict(sys.modules,{'staging_action':staging,'encrypted_cleanup_action':cleanup}):
   spec=importlib.util.spec_from_file_location('isolated_broker',ROOT/'staging_broker.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
  connection=Socket([request],uid);listener=Mock();listener.accept.side_effect=[(connection,None),Done()]
  with patch.dict(m.os.environ,{'LISTEN_FDS':'1'}),patch.object(m.socket,'socket',return_value=listener),patch.object(m.pwd,'getpwnam',return_value=types.SimpleNamespace(pw_uid=999)),contextlib.redirect_stdout(io.StringIO()):
   with self.assertRaises(Done):m.main()
  return json.loads(connection.sent[0]),staging.start,cleanup.start
 def test_broker_fixed_dispatch(self):
  for action in ['cleanup','recover','encrypted']:
   with self.subTest(action=action):
    v,staging,cleanup=self.broker(json.dumps({'action':action}).encode()+b'\n');self.assertTrue(v['accepted'])
    if action=='encrypted':cleanup.assert_called_once_with();staging.assert_not_called()
    else:staging.assert_called_once_with(action);cleanup.assert_not_called()
 def test_broker_rejects_other_uid(self):
  v,a,b=self.broker(b'{"action":"encrypted"}\n',uid=1001);self.assertEqual(v['kind'],'validation');a.assert_not_called();b.assert_not_called()
 def test_broker_rejects_extra_fields_and_oversize(self):
  for request in [b'{"action":"encrypted","command":"ignored"}\n',b'x'*257+b'\n']:
   v,a,b=self.broker(request);self.assertEqual(v['kind'],'validation');a.assert_not_called();b.assert_not_called()
 def test_broker_root_allowed(self):
  v,a,b=self.broker(b'{"action":"encrypted"}\n',uid=0);self.assertTrue(v['accepted']);b.assert_called_once()
 def test_attribution_context(self):
  a=operation_audit.context('192.0.2.1');b=operation_audit.context('192.0.2.1');self.assertNotEqual(a['request_id'],b['request_id']);self.assertEqual(a['actor'],'shared-dashboard-admin')
  with self.assertRaises(ValueError):operation_audit.context('not an address')
 def test_audit_excludes_unselected_payload(self):
  v=operation_audit.event({'action':'arbitrary','vmid':True,'unrelated':'do not copy'},operation_audit.context('192.0.2.1'),'denied',{'cleanup'},reason='untrusted')
  self.assertEqual(v['operation_action'],'invalid-or-missing');self.assertNotIn('unrelated',v);self.assertNotIn('target_vmid',v);self.assertNotIn('reason',v)
 def test_audit_bounded_targets(self):
  v=operation_audit.event({'action':'cleanup','vmids':[100,101]},operation_audit.context('192.0.2.1'),'accepted',{'cleanup'},reason='validation_rejected');self.assertEqual(v['target_vmids'],[100,101]);self.assertEqual(v['reason'],'validation_rejected')
if __name__=='__main__':unittest.main()
