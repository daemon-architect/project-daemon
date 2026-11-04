import unittest
from pathlib import Path
import install
BASE=Path(__file__).parent

class Transport(unittest.TestCase):
    def raw(self):return (BASE/'phoenix-watchdog.sh').read_bytes()
    def test_tls_is_fixed_verified_loopback(self):
        x=install.render_wrapper(self.raw(),Path('/usr/local/lib/daemon/watchdog_supervision.py'),Path('/etc/daemon/pki/phoenix/root-ca.crt'),'tls').decode()
        self.assertIn('URL="https://127.0.0.1:9400/api/v1/session"',x)
        self.assertIn('--cacert "/etc/daemon/pki/phoenix/root-ca.crt"',x)
        self.assertNotIn(' -k',x);self.assertNotIn('--insecure',x)
        self.assertIn('systemctl restart "$SERVICE"',x)
    def test_explicit_legacy_keeps_canonical_source(self):
        self.assertEqual(install.render_wrapper(self.raw(),Path('/usr/local/lib/daemon/watchdog_supervision.py'),Path('/unused'),'legacy-http'),self.raw())
    def test_empty_or_unknown_mode_rejected(self):
        for mode in ['','http','https',None]:
            with self.assertRaises(ValueError):install.render_wrapper(self.raw(),Path('/supervisor'),Path('/ca'),mode)
    def test_unknown_source_refused(self):
        with self.assertRaises(ValueError):install.render_wrapper(b'unknown',Path('/supervisor'),Path('/ca'),'tls')
    def test_unsafe_ca_path_refused(self):
        for ca in ['relative','/bad"quote','/bad$substitution','/bad`command','/bad\nnewline']:
            with self.assertRaises(ValueError):install.render_wrapper(self.raw(),Path('/supervisor'),Path(ca),'tls')
    def test_prefix_paths_and_timeouts_preserved(self):
        x=install.render_wrapper(self.raw(),Path('/candidate/supervisor.py'),Path('/candidate/root-ca.crt'),'tls').decode()
        self.assertIn('/candidate/supervisor.py',x);self.assertIn('/candidate/root-ca.crt',x)
        self.assertIn('--connect-timeout 2',x);self.assertIn('--max-time 5',x)
    def test_unknown_transport_rejected_before_file_access(self):
        with self.assertRaises(ValueError):install.install('/','/missing-profile','other')
