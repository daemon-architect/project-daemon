import importlib.util,json,pathlib,tempfile,types,unittest
from repair_monitoring import patch,EXTRA
# Test the deployed supervisor using mocked services and temporary evidence files.
class RecoveryTests(unittest.TestCase):
 def setUp(self):
  spec=importlib.util.spec_from_file_location('watchdog',pathlib.Path(__file__).with_name('watchdog.py'))
  self.w=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.w)
 def test_age_and_unavailable(self):
  w=self.w
  self.assertIsNone(w.check({'observed_at':1000},180,1100))
  for d in [{'observed_at':500},{'observed_at':1200},{'observed_at':1000,'available':False}]:self.assertTrue(w.check(d,180,1100))
 def test_retry_limit(self):
  self.assertFalse(self.w.permitted([1000],1100));self.assertFalse(self.w.permitted([1000,2000,3000],5000));self.assertTrue(self.w.permitted([1000],2000))
 def exercise(self,running=False,paused=False):
  w=self.w
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d);w.STATE=p;w.PRIVATE=p/'private';w.OUTPUT=p/'result.json';w.PAUSE=p/'pause';w.TARGETS=[('test','input.json','test-collector',180,[])];calls=[]
   if paused:w.PAUSE.touch()
   def cmd(a):
    calls.append(a)
    if a[:2]==['systemctl','show']:return 0,'elapsed'
    if a[:2]==['systemctl','is-active']:return (0,'active') if a[2].endswith('.timer') or running else (3,'inactive')
    if a[:2]==['systemctl','is-enabled']:return 0,'enabled'
    return 0,''
   w.command=cmd;w.main();first=json.loads(w.OUTPUT.read_text());saved=list(calls);calls.clear();w.main()
   self.assertFalse(any(a[:2]==['systemctl','start'] for a in calls));return first,saved
 def test_elapsed_timer_rearmed(self):
  data,calls=self.exercise();self.assertIn(['systemctl','restart','test-collector.timer'],calls);self.assertFalse(any(a[:2]==['systemctl','restart'] and a[-1].endswith('.service') for a in calls));self.assertEqual(data['state'],'attention')
 def test_running_collector_not_interrupted(self):
  _,calls=self.exercise(running=True);self.assertFalse(any(a[1] in ['start','restart'] for a in calls if a[0]=='systemctl'))
 def test_maintenance_respected(self):
  _,calls=self.exercise(paused=True);self.assertFalse(any(a[1] in ['start','restart'] for a in calls if a[0]=='systemctl'))
if __name__=='__main__':unittest.main()

class DependencyTests(unittest.TestCase):
 def test_storage_node_selection(self):
  from repair_dependencies import SELECTOR
  def valid(n):
   if n not in ['forge-01','forge-02']:raise ValueError('Unsupported node')
   return n
  ns={'inventory_node':valid};exec(SELECTOR,ns);choose=ns['content_node']
  self.assertEqual(choose({'config':{'nodes':'forge-02'}}),'forge-02')
  self.assertEqual(choose({'config':{}}),'forge-01')
  with self.assertRaises(ValueError):choose({'config':{'nodes':'invalid'}})
 def test_zfs_only_exact_success_ignored(self):
  from repair_dependencies import HELPERS
  ns={'check':lambda d,ttl,now: None if d.get('fresh') else 'stale'};exec(HELPERS,ns)
  self.assertEqual(ns['normalized_evidence']('storage',{'errors':['No known data errors','checksum failure']})['errors'],['checksum failure'])
  self.assertEqual(ns['normalized_evidence']('other',{'errors':['No known data errors']})['errors'],['No known data errors'])
 def test_offline_requires_fresh_exact_inventory(self):
  from repair_dependencies import HELPERS
  ns={'check':lambda d,ttl,now: None if d.get('fresh') else 'stale'};exec(HELPERS,ns)
  inv={'fresh':True,'guests':[{'vmid':680,'name':'RANGE-SRV-SCAN01','status':'stopped'}]}
  self.assertTrue(ns['expected_offline']('scanner',inv,0));inv['fresh']=False;self.assertFalse(ns['expected_offline']('scanner',inv,0))
