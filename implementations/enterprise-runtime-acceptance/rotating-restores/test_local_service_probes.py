import json,pathlib,ssl,tempfile,unittest
from unittest.mock import MagicMock,patch
import local_service_probes as p
class ConfiguredGrafanaContracts(unittest.TestCase):
 def config(self,root,text):
  cfg=pathlib.Path(root)/'grafana.ini';cfg.write_text('[server]\n'+text);return str(cfg)
 def test_nonlocal_address_is_refused_before_connect(self):
  with tempfile.TemporaryDirectory() as root,patch('socket.create_connection') as connect:
   cfg=self.config(root,'protocol=https\nhttp_addr=203.0.113.10\nhttp_port=3000\n');self.assertFalse(p.grafana_health(cfg));connect.assert_not_called()
 def test_http_uses_configured_port_subpath_and_database_health(self):
  with tempfile.TemporaryDirectory() as root,patch('socket.create_connection') as connect,patch('http.client.HTTPResponse') as response:
   cfg=self.config(root,'protocol=http\nhttp_addr=127.0.0.1\nhttp_port=3300\nserve_from_sub_path=true\nroot_url=http://grafana.example.invalid:3300/grafana\n');response.return_value.status=200;response.return_value.read.return_value=b'{"database":"ok","version":"fixture"}';self.assertTrue(p.grafana_health(cfg));connect.assert_called_once_with(('127.0.0.1',3300),timeout=8);self.assertIn(b'GET /grafana/api/health',connect.return_value.sendall.call_args.args[0]);response.return_value.read.return_value=b'{"database":"failed","version":"fixture"}';self.assertFalse(p.grafana_health(cfg))
 def test_https_uses_actual_trust_root_and_certificate_dns(self):
  with tempfile.TemporaryDirectory() as root,patch('socket.create_connection'),patch('http.client.HTTPResponse') as response,patch('ssl.create_default_context') as context,patch('ssl._ssl._test_decode_cert',return_value={'subjectAltName':[('DNS','grafana.example.invalid')]}):
   cfg=self.config(root,'protocol=https\nhttp_addr=127.0.0.1\nhttp_port=3300\nroot_url=https://grafana.example.invalid:3300/\ncert_file=/fixture/public-cert.pem\n');ca=pathlib.Path(root)/'root.crt';ca.write_text('fixture-public-CA');response.return_value.status=200;response.return_value.read.return_value=b'{"database":"ok","version":"fixture"}';self.assertTrue(p.grafana_health(cfg,str(ca)));context.assert_called_once_with(cafile=str(ca));self.assertEqual(context.return_value.wrap_socket.call_args.kwargs['server_hostname'],'grafana.example.invalid')
 def test_tls_failure_has_no_insecure_http_fallback(self):
  with tempfile.TemporaryDirectory() as root,patch('socket.create_connection') as connect,patch('ssl.create_default_context') as context,patch('ssl._ssl._test_decode_cert',return_value={'subjectAltName':[('DNS','grafana.example.invalid')]}):
   cfg=self.config(root,'protocol=https\nhttp_addr=127.0.0.1\nhttp_port=3300\nroot_url=https://grafana.example.invalid:3300/\ncert_file=/fixture/public-cert.pem\n');context.return_value.wrap_socket.side_effect=ssl.SSLCertVerificationError('fixture untrusted certificate');self.assertFalse(p.grafana_health(cfg));connect.return_value.sendall.assert_not_called()
if __name__=='__main__':unittest.main()
