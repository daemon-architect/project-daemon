import json,unittest
from unittest.mock import patch
import functional_assurance as a
class Response:
 status=200
 def __init__(self,body):self.body=body
 def __enter__(self):return self
 def __exit__(self,*args):pass
 def read(self,n):return self.body[:n]
class WebContracts(unittest.TestCase):
 def check_body(self,body,**fields):
  item={'id':'fixture','name':'Fixture web','url':'https://fixture.invalid/login','body_contains':['Login - Fixture'],'body_excludes':['You are offline'],**fields}
  with patch.object(a.ssl,'create_default_context'),patch.object(a.urllib.request,'build_opener') as opener:
   opener.return_value.open.return_value=Response(body);return a.https_check(item,'/fixture/ca')
 def test_expected_page_passes(self):self.assertEqual(self.check_body(b'<title>Login - Fixture</title>')['state'],'pass')
 def test_offline_fallback_never_passes(self):self.assertEqual(self.check_body(b'Login - Fixture You are offline')['state'],'fail')
 def test_wrong_application_page_never_passes(self):self.assertEqual(self.check_body(b'<title>Different application</title>')['state'],'fail')
 def test_incomplete_page_never_passes(self):self.assertEqual(self.check_body(b'Login - Fixture',max_body_bytes=8)['state'],'fail')
 def test_large_real_login_requires_explicit_bound(self):
  b=b'Login - Fixture'+b'x'*300000;self.assertEqual(self.check_body(b)['state'],'fail');self.assertEqual(self.check_body(b,max_body_bytes=524288)['state'],'pass')
 def test_invalid_or_unbounded_configuration_never_passes(self):
  for limit in [True,0,1048577,'unlimited']:self.assertEqual(self.check_body(b'Login - Fixture',max_body_bytes=limit)['state'],'fail')
 def test_body_is_not_exposed_in_error_receipt(self):
  r=self.check_body(b'private-fixture-body');self.assertEqual(r['state'],'fail');self.assertNotIn('private-fixture-body',json.dumps(r))
 def test_marker_schema_is_bounded(self):
  for markers in ['string',['x'*257],['x']*9,[True]]:self.assertEqual(self.check_body(b'Login - Fixture',body_contains=markers)['state'],'fail')
if __name__=='__main__':unittest.main()
