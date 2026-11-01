import copy,json,pathlib,runpy,sys,tempfile,types,unittest
from unittest.mock import patch
P=pathlib.Path(__file__).with_name('daemon-caladan-network')
class ProgressPath(unittest.TestCase):
 def fixture(self,phase,prior_bytes=100,new_bytes=200):
  calls=[];enriched=[];old={'available':True,'task_state':'RUNNING','recovery_phase':phase,'tasks':[{'id':2,'progress':{'bytes_sent':prior_bytes,'bytes_total':1000}}],'progress':{'bytes_sent':prior_bytes,'bytes_total':1000},'last_progress_at':123}
  new=copy.deepcopy(old);new['tasks'][0]['progress']['bytes_sent']=new_bytes;new['progress']['bytes_sent']=new_bytes
  def enrich(m,*args):enriched.append(True);m['progress']={}
  def run(args,**kwargs):
   calls.append(args)
   if '-F' in args:return types.SimpleNamespace(returncode=0,stdout=json.dumps({'available':True,'members':[],'migration':new}))
   if kwargs.get('input','').startswith('import pathlib,json,time'):return types.SimpleNamespace(returncode=0,stdout=json.dumps({'available':False}))
   return types.SimpleNamespace(returncode=0,stdout=json.dumps({'available':False}))
  real=pathlib.Path
  with tempfile.TemporaryDirectory() as d:
   b=real(d);(b/'cumulative_progress.py').write_text('# synthetic historical observer source\n');(b/'caladan-network-current.json').write_text(json.dumps({'migration':old}));(b/'migration-progress-config.json').write_text(json.dumps({'target':'example/dataset@held','source_host':'192.0.2.1'}))
   def path(value):return b/real(value).name if str(value).startswith('/opt/daemon/state/phoenix/') or str(value)=='/usr/local/sbin/cumulative_progress.py' else real(value)
   with patch('pathlib.Path',side_effect=path),patch('subprocess.run',side_effect=run),patch('time.time',return_value=1000),patch.dict(sys.modules,{'cumulative_progress':types.SimpleNamespace(enrich=enrich)}):runpy.run_path(str(P),run_name='path_test')
   result=json.loads((b/'caladan-network-current.json').read_text())['migration']
  return result,calls,enriched
 def test_production_retains_native_counter_and_avoids_sender_probe(self):
  r,calls,used=self.fixture('production_recovery');self.assertEqual(r['progress']['bytes_sent'],200);self.assertEqual(r['tasks'][0]['progress']['bytes_sent'],200);self.assertEqual(len(calls),2);self.assertFalse(used)
 def test_actual_byte_change_refreshes_progress_time(self):
  r,_,_=self.fixture('production_recovery');self.assertEqual(r['last_progress_at'],1000)
 def test_unchanged_bytes_do_not_become_progress(self):
  r,_,_=self.fixture('production_recovery',new_bytes=100);self.assertEqual(r['last_progress_at'],123)
 def test_historical_path_is_preserved(self):
  r,calls,used=self.fixture('historical_or_unverified');self.assertEqual(len(calls),3);self.assertTrue(used)
if __name__=='__main__':unittest.main()
