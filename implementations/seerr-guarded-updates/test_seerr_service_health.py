import unittest
from seerr_service_health import wait_ready
class ReadinessTests(unittest.TestCase):
 def run_case(self,values,version='3.5.1'):
  now=[0];seen=iter(values)
  def probe(t):
   v=next(seen,None)
   if isinstance(v,Exception):raise v
   return v
  def sleep(t):now[0]+=t
  return wait_ready(version,timeout=3,probe=probe,clock=lambda:now[0],sleep=sleep)
 def test_delayed_start_passes(self):self.assertEqual(self.run_case([None,{'version':'3.5.1','public_settings':True}])['version'],'3.5.1')
 def test_old_version_does_not_pass(self):
  with self.assertRaises(RuntimeError):self.run_case([{'version':'3.5.0','public_settings':True}]*4)
 def test_missing_settings_does_not_pass(self):
  with self.assertRaises(RuntimeError):self.run_case([{'version':'3.5.1'}]*4)
 def test_unavailable_request_retries_with_deadline(self):
  self.assertTrue(self.run_case([OSError(),{'version':'v3.5.1','public_settings':True}])['public_settings'])
 def test_preflight_can_verify_existing_release(self):self.assertTrue(self.run_case([{'version':'3.5.0','public_settings':True}],version=None)['public_settings'])
if __name__=='__main__':unittest.main()
