import importlib.util,pathlib,tempfile,unittest,time
s=importlib.util.spec_from_file_location('academy',pathlib.Path(__file__).with_name('academy.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Exercises(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();m.ROOT=pathlib.Path(self.tmp.name)
 def tearDown(self):self.tmp.cleanup()
 def test_lifecycle_all_exercises(self):
  for ex in m.CATALOG:
   d=m.control({'action':'start','exercise':ex});r=d['id']
   self.assertTrue(m.control({'action':'verify','run':r})['verification']['vulnerable_behavior_observed'])
   m.control({'action':'remediate','run':r});self.assertTrue(m.control({'action':'verify','run':r})['verification']['remediation_passed'])
   d=m.control({'action':'reset','run':r});self.assertFalse(d['fixed']);self.assertEqual(d['generation'],2);self.assertNotIn('verification',d)
   self.assertTrue(m.control({'action':'verify','run':r})['verification']['vulnerable_behavior_observed'])
   m.control({'action':'stop','run':r})
   with self.assertRaises(ValueError):m.control({'action':'verify','run':r})
 def test_scoping_and_expiry(self):
  with self.assertRaises(ValueError):m.read('../../etc/passwd')
  d=m.create('access');d['expires_at']=0;m.save(d)
  with self.assertRaises(ValueError):m.control({'action':'verify','run':d['id']})
 def test_separate_sessions(self):
  a=m.create('access');b=m.create('access');m.control({'action':'remediate','run':a['id']});self.assertFalse(m.read(b['id'])['fixed'])
 def test_sql_stays_in_memory(self):
  d=m.create('injection');r=m.request(d,'search',{'term':"'; ATTACH DATABASE '/tmp/nope' AS x; --"});self.assertEqual(r['status'],400)
if __name__=='__main__':unittest.main()
