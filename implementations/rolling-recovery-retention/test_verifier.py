import unittest,types,sys,importlib.util
sys.modules.setdefault('truenas_api_client',types.SimpleNamespace(Client=None))
spec=importlib.util.spec_from_file_location('verifier',__file__.replace('test_verifier.py','completion_verifier.py'));v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
class RollingTests(unittest.TestCase):
 def fixture(self):
  p={'Datastore00/d'+str(i):{} for i in range(13)};c={n.replace('Datastore00/','Datastore00/encrypted/')+'@auto-example':str(i) for i,n in enumerate(p)};return p,c
 def test_current_guids(self):
  p,c=self.fixture();r=v.rolling_expected(p,c,'auto-example');self.assertEqual(len(r),13);self.assertEqual(r['Datastore00/d0@auto-example']['guid'],'0')
 def test_missing_source_fails(self):
  p,c=self.fixture();c.pop(next(iter(c)))
  with self.assertRaises(AssertionError):v.rolling_expected(p,c,'auto-example')
 def test_wrong_day_fails(self):
  p,c=self.fixture()
  with self.assertRaises(AssertionError):v.rolling_expected(p,c,'wrong-day')
 def test_inventory_drift_fails(self):
  p,c=self.fixture();p.pop(next(iter(p)))
  with self.assertRaises(AssertionError):v.rolling_expected(p,c,'auto-example')
if __name__=='__main__':unittest.main()
