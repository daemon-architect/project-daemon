import importlib.util,json,pathlib,tempfile,unittest
SPEC=importlib.util.spec_from_file_location('watchdog',pathlib.Path(__file__).with_name('watchdog.py'))
w=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(w)
class WatchdogTests(unittest.TestCase):
 def test_nested_stale_and_future(self):
  self.assertIsNone(w.check({'observed_at':1000},180,1100))
  self.assertTrue(w.check({'observed_at':500},180,1100))
  self.assertTrue(w.check({'observed_at':1200},180,1100))
  self.assertTrue(w.check({'observed_at':1000,'available':False},180,1100))
  self.assertTrue(w.problems({'observed_at':1100,'endpoint':{'observed_at':500}},180,[('endpoint',180)],1100))
 def test_limits(self):
  self.assertFalse(w.permitted([1000],1100))
  self.assertFalse(w.permitted([1000,2000,3000],5000))
  self.assertTrue(w.permitted([1000],2000))
 def test_recovery_and_maintenance(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d);w.STATE=p;w.PRIVATE=p/'private';w.OUTPUT=p/'result.json';w.PAUSE=p/'pause';w.TARGETS=[('test','input.json','test-collector',180,[])];calls=[]
   def cmd(args):
    calls.append(args)
    if args[:2]==['systemctl','is-active']:return (0,'active') if args[2].endswith('.timer') else (3,'inactive')
    if args[:2]==['systemctl','is-enabled']:return 0,'enabled'
    return 0,''
   w.command=cmd
   w.main();first=json.loads(w.OUTPUT.read_text());self.assertEqual(first['state'],'attention');self.assertIn('queued',first['checks'][0]['action'])
   calls.clear();w.main();self.assertFalse(any(x[:2]==['systemctl','start'] for x in calls))
   w.PAUSE.touch();(w.PRIVATE/'attempts.json').unlink();calls.clear();w.main();self.assertFalse(any(x[:2]==['systemctl','start'] for x in calls));self.assertTrue(json.loads(w.OUTPUT.read_text())['maintenance_override'])
   (p/'input.json').write_text(json.dumps({'observed_at':w.time.time()}));w.main();self.assertEqual(json.loads(w.OUTPUT.read_text())['state'],'healthy')
if __name__=='__main__':unittest.main()
