import ast,io,os,pathlib,ssl,types,unittest
from urllib.parse import urlparse,quote
from unittest.mock import patch

SOURCE=pathlib.Path(__file__).resolve().parents[1]/'payload/opt/daemon/phoenix/api/server.py'
class AccessContracts(unittest.TestCase):
 def handler(self,path,mode='read_only',secure=True,signed=True,host='phoenix.daemon.home.arpa'):
  tree=ast.parse(SOURCE.read_text());cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Handler');fn=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='access')
  ns={'os':os,'ssl':types.SimpleNamespace(SSLSocket=type('TLS',(),{})),'urlparse':urlparse,'quote':quote,'json':__import__('json'),'DEPLOYMENT_MODE':mode,'NEXT_UI_FILES':{},'session_auth':types.SimpleNamespace(authenticated=lambda h:signed)}
  exec(compile(ast.Module(body=[fn],type_ignores=[]),'access','exec'),ns)
  h=types.SimpleNamespace(path=path,headers={'Host':host,'X-Phoenix-Operation':'1'},client_address=('127.0.0.1',1),connection=ns['ssl'].SSLSocket() if secure else object(),send_json=lambda data,code=200,**kw:responses.append((code,data)),request_origin=lambda:'https://phoenix.daemon.home.arpa',send_response=lambda code:responses.append((code,None)),send_header=lambda *x:None,end_headers=lambda:None)
  responses=[];return h,lambda mutation=False:ns['access'](h,mutation),responses
 def test_read_only_blocks_mutations_even_from_loopback(self):
  for path in ['/api/v1/operations','/api/v1/media/staging-action','/api/v1/records','/api/v1/tools/run']:
   h,call,r=self.handler(path,secure=False);self.assertFalse(call(True));self.assertEqual(r[-1][0],403)
 def test_read_only_blocks_operational_get_sessions(self):
  for path in ['/console','/terminal','/api/v1/ssh-launcher','/api/v1/console/session','/api/v1/terminal/connect']:
   h,call,r=self.handler(path);self.assertFalse(call());self.assertEqual(r[-1][0],403)
 def test_read_only_keeps_authenticated_evidence_reads(self):
  for path in ['/api/v1/functional-health','/api/v1/restore-assurance']:
   h,call,r=self.handler(path);self.assertTrue(call());self.assertEqual(r,[])
 def test_external_read_requires_authentication(self):
  h,call,r=self.handler('/api/v1/functional-health',signed=False);self.assertFalse(call());self.assertEqual(r[-1][0],401)
 def test_full_mode_preserves_operational_access(self):
  h,call,r=self.handler('/api/v1/operations',mode='full');self.assertTrue(call(True))
 def test_bad_host_rejected(self):
  h,call,r=self.handler('/api/v1/functional-health',host='foreign.invalid');self.assertFalse(call());self.assertEqual(r[-1][0],421)
 def test_read_only_session_reports_actions_disabled(self):
  h,call,r=self.handler('/api/v1/session');self.assertFalse(call());self.assertFalse(r[-1][1]['actions_enabled'])
 def test_clean_install_host_override_is_explicit(self):
  with patch.dict(os.environ,{'PHOENIX_ALLOWED_HOSTS':'restore.invalid,localhost'}):
   h,call,r=self.handler('/api/v1/functional-health',host='restore.invalid');self.assertTrue(call())
if __name__=='__main__':unittest.main()
