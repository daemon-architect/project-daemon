import socket,ssl,unittest,urllib.error
from safe_failure_category import failure_category as classify
class Errors(unittest.TestCase):
 def test_dns(self):self.assertEqual(classify(urllib.error.URLError(socket.gaierror(-2,'private data'))),'dns_resolution_failed')
 def test_certificate(self):self.assertEqual(classify(urllib.error.URLError(ssl.SSLCertVerificationError(1,'private data'))),'tls_certificate_verification_failed')
 def test_timeout(self):self.assertEqual(classify(urllib.error.URLError(TimeoutError('private data'))),'request_timed_out')
 def test_unknown_never_prints_message(self):self.assertEqual(classify(urllib.error.URLError('private data')),'unclassified_error')
if __name__=='__main__':unittest.main()
