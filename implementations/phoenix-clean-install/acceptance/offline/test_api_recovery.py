import unittest
from verify_api_recovery import identity

class Isolation(unittest.TestCase):
    def good(self):return {'schema':'daemon.isolated-api-proof.v1','run_id':'a'*32,'git_commit':'b'*40,'vmid':9911,'deadline':2000}
    def check(self, marker=None, **kw):
        values=dict(run_id='a'*32,commit='b'*40,interfaces=['lo'],hostname='phoenix-clean-verify',now=1000);values.update(kw)
        return identity(self.good() if marker is None else marker,**values)
    def test_owned_candidate_accepted(self):self.check()
    def test_wrong_identity_refused(self):
        for k,v in [('run_id','c'*32),('git_commit','c'*40),('vmid',100),('schema','other')]:
            with self.subTest(k=k),self.assertRaises(ValueError):self.check(dict(self.good(),**{k:v}))
    def test_any_nic_refused(self):
        with self.assertRaises(ValueError):self.check(interfaces=['lo','eth0'])
    def test_wrong_hostname_refused(self):
        with self.assertRaises(ValueError):self.check(hostname='production')
    def test_expired_or_short_lease_refused(self):
        for stamp in [0,1100,1180,True,'2000',7000]:
            with self.subTest(stamp=stamp),self.assertRaises(ValueError):self.check(dict(self.good(),deadline=stamp))
    def test_invalid_nonce_or_commit_refused(self):
        for kw in [{'run_id':'other'},{'commit':'other'}]:
            with self.assertRaises(ValueError):self.check(**kw)

class Liveness(unittest.TestCase):
    def response(self, body, status=200):
        import json
        from unittest.mock import MagicMock,patch
        import verify_api_recovery as v
        r=MagicMock();r.__enter__.return_value=r;r.status=status;r.read.return_value=json.dumps(body).encode()
        with patch.object(v.urllib.request,'urlopen',return_value=r) as opener:
            result=v.healthy(None)
            self.assertEqual(opener.call_args.args[0],'https://127.0.0.1:9400/api/v1/session')
            return result
    def test_anonymous_readonly_session_passes(self):self.assertTrue(self.response({'authenticated':False,'actions_enabled':False}))
    def test_incomplete_or_privileged_session_refused(self):
        for body in [{},{'authenticated':True,'actions_enabled':False},{'authenticated':False,'actions_enabled':True}]:self.assertFalse(self.response(body))
    def test_unauthorized_status_refused(self):self.assertFalse(self.response({'authenticated':False,'actions_enabled':False},401))
