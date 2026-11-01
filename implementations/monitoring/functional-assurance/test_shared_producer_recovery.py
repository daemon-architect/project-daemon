import ast,fcntl,math,pathlib,tempfile,time,unittest
P=pathlib.Path(__file__).parent/'monitoring/coverage_freshness.py';tree=ast.parse(P.read_text());ns={'math':math};body=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name in ['producer_attempts','permitted','main']];exec(compile(ast.Module(body=body,type_ignores=[]),'shared-producer-actual-functions','exec'),ns)
class SharedProducerRecovery(unittest.TestCase):
 def targets(self):return [('recovery','restore.json','collector',180,[]),('inventory','inventory.json','collector',180,[]),('other','other.json','another',180,[])]
 def test_recent_shared_attempt_prevents_a_second_queue(self):
  history={'recovery':[990],'inventory':[]};attempts=ns['producer_attempts'](history,self.targets(),'collector',1000);self.assertEqual(attempts,[990]);self.assertFalse(ns['permitted'](attempts,1000))
 def test_other_collectors_do_not_consume_the_budget(self):self.assertEqual(ns['producer_attempts']({'other':[990]},self.targets(),'collector',1000),[])
 def test_history_is_preserved_and_duplicate_timestamps_count_once(self):
  history={'recovery':[990],'inventory':[990]};self.assertEqual(ns['producer_attempts'](history,self.targets(),'collector',1000),[990]);self.assertEqual(history,{'recovery':[990],'inventory':[990]})
 def test_stale_future_and_malformed_entries_are_not_attempts(self):self.assertEqual(ns['producer_attempts']({'recovery':[-90000,1001,float('nan'),'invalid',True,900]},self.targets(),'collector',1000),[900])
 def test_combined_daily_limit_is_not_multiplied_by_views(self):self.assertFalse(ns['permitted'](ns['producer_attempts']({'recovery':[10000,20000],'inventory':[30000]},self.targets(),'collector',40000),40000))
 def test_actual_guard_main_queues_shared_collector_only_once(self):
  with tempfile.TemporaryDirectory() as directory:
   root=pathlib.Path(directory);store={};calls=[]
   def read(p):return store.get(str(p),{})
   def write(p,d):store[str(p)]=d
   def command(args):
    calls.append(args)
    if args[1:2]==['is-enabled']:return 0,'enabled'
    if args[1:2]==['is-active']:return (0,'active') if args[-1].endswith('.timer') else (3,'inactive')
    if args[1:2]==['show']:return 0,'waiting'
    return 0,''
   context={**ns,'PRIVATE':root/'private','PAUSE':root/'pause','STATE':root/'state','OUTPUT':root/'out.json','TARGETS':self.targets()[:2],'fcntl':fcntl,'time':time,'read':read,'write':write,'command':command,'normalized_evidence':lambda name,d:d,'expected_offline':lambda *a:False,'problems':lambda *a:[{'source':'clock','reason':'controlled stale fixture'}],'epoch':lambda v:None,'supervision_row':lambda *a:{'state':'healthy'},'classify':lambda *a:{}}
   local={};exec(compile(ast.Module(body=body,type_ignores=[]),'actual-shared-guard','exec'),context,local);context.update(local);context['main']()
   starts=[a for a in calls if a[:3]==['systemctl','start','--no-block']];self.assertEqual(starts,[['systemctl','start','--no-block','collector.service']]);self.assertEqual(len(store[str(root/'private/attempts.json')]['recovery']),1);self.assertEqual(store[str(root/'private/attempts.json')]['inventory'],[])
if __name__=='__main__':unittest.main()
