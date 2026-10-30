import io, json, ssl, unittest
from grafana_renewal_health import wait_for_health
class Response(io.BytesIO):
    status=200
class Clock:
    def __init__(self):self.t=0
    def now(self):return self.t
    def sleep(self,value):self.t+=value
class HealthTests(unittest.TestCase):
    def call(self,fetch,clock=None,context=None,timeout=90):
        c=clock or Clock();ctx=context or object()
        return wait_for_health('https://monitor.example.invalid/api/health',ctx,timeout,fetch=fetch,monotonic=c.now,sleep=c.sleep)
    def test_accepts_healthy_database(self):
        result=self.call(lambda *a,**k:Response(b'{"database":"ok"}'))
        self.assertTrue(result['healthy']);self.assertEqual(result['attempts'],1)
    def test_startup_longer_than_old_budget_is_allowed(self):
        c=Clock()
        def fetch(*args,**kw):
            if c.t<55:raise ConnectionRefusedError()
            return Response(b'{"database":"ok"}')
        result=self.call(fetch,c)
        self.assertTrue(result['healthy']);self.assertEqual(result['elapsed_seconds'],55)
    def test_permanent_failure_is_bounded(self):
        c=Clock()
        def fetch(*args,**kw):raise TimeoutError()
        result=self.call(fetch,c)
        self.assertFalse(result['healthy']);self.assertEqual(c.t,90)
    def test_http_200_is_not_sufficient(self):
        result=self.call(lambda *a,**k:Response(b'{"database":"failed"}'),timeout=3)
        self.assertFalse(result['healthy']);self.assertEqual(result['last_error_type'],'UnhealthyResponse')
    def test_tls_failure_does_not_pass(self):
        def fetch(*a,**k):raise ssl.SSLCertVerificationError()
        result=self.call(fetch,timeout=2)
        self.assertFalse(result['healthy']);self.assertEqual(result['last_error_type'],'SSLCertVerificationError')
    def test_original_trust_context_is_used(self):
        ctx=object();seen=[]
        def fetch(*a,**k):seen.append(k);return Response(b'{"database":"ok"}')
        self.call(fetch,context=ctx)
        self.assertIs(seen[0]['context'],ctx);self.assertLessEqual(seen[0]['timeout'],2)
    def test_cleartext_and_missing_context_are_rejected(self):
        for url,context in [('http://monitor.example.invalid/api/health',object()),('https://monitor.example.invalid/api/health',None)]:
            with self.subTest(url=url),self.assertRaises(ValueError):wait_for_health(url,context)
if __name__=='__main__':unittest.main()
