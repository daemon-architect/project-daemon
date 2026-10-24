"""Exercise the recovered access decision without network, real sessions or workers."""
import unittest
from unittest.mock import patch
import access_policy as p
class TLS:pass
class Handler:
 access=p.access
 def __init__(self,path='/api/v1/example',tls=True,client='192.0.2.55',headers=None):
  self.path=path;self.connection=TLS() if tls else object();self.client_address=(client,1);self.headers={'Host':'phoenix.example.invalid',**(headers or {})};self.status=None;self.response_headers={}
 def send_json(self,body,status=200,**kw):self.status=status
 def send_response(self,status):self.status=status
 def send_header(self,k,v):self.response_headers[k]=v
 def end_headers(self):pass
 def request_origin(self):return 'https://phoenix.example.invalid'
class PolicyTests(unittest.TestCase):
 def setUp(self):
  self.tls=patch.object(p.ssl,'SSLSocket',TLS);self.tls.start();self.addCleanup(self.tls.stop)
  self.auth=patch.object(p.session_auth,'authenticated',return_value=False);self.auth.start();self.addCleanup(self.auth.stop)
 def test_remote_plaintext_read_redirects(self):
  h=Handler(tls=False);self.assertFalse(h.access());self.assertEqual(h.status,308)
 def test_plaintext_mutation_denied(self):
  h=Handler(tls=False,client='127.0.0.1');self.assertFalse(h.access(True));self.assertEqual(h.status,403)
 def test_loopback_read_exception(self):
  self.assertTrue(Handler(tls=False,client='127.0.0.1').access())
 def test_loopback_console_excluded(self):
  h=Handler(path='/api/v1/console/ticket',tls=False,client='127.0.0.1');self.assertFalse(h.access());self.assertEqual(h.status,308)
 def test_remote_tls_api_requires_session(self):
  h=Handler();self.assertFalse(h.access());self.assertEqual(h.status,401)
 def test_public_shell_without_session(self):self.assertTrue(Handler(path='/').access())
 def test_unknown_host_rejected(self):
  h=Handler(headers={'Host':'untrusted.example.invalid'});self.assertFalse(h.access());self.assertEqual(h.status,421)
 def test_operation_header_required(self):
  h=Handler();self.assertFalse(h.access(True));self.assertEqual(h.status,403)
 def test_wrong_origin_denied(self):
  h=Handler(headers={'X-Phoenix-Operation':'1','Origin':'https://other.example.invalid'});self.assertFalse(h.access(True));self.assertEqual(h.status,403)
 def test_authenticated_mutation_passes_boundary(self):
  with patch.object(p.session_auth,'authenticated',return_value=True):
   self.assertTrue(Handler(headers={'X-Phoenix-Operation':'1','Origin':'https://phoenix.example.invalid'}).access(True))
 def test_missing_origin_allowed_with_header_and_session(self):
  with patch.object(p.session_auth,'authenticated',return_value=True):self.assertTrue(Handler(headers={'X-Phoenix-Operation':'1'}).access(True))
 def test_secure_loopback_still_requires_session(self):
  h=Handler(client='127.0.0.1');self.assertFalse(h.access());self.assertEqual(h.status,401)
if __name__=='__main__':unittest.main()
