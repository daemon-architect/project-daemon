import copy,json,pathlib,tempfile,time,types,unittest
from unittest.mock import patch
import delivery_assurance as d
class Contracts(unittest.TestCase):
 def config(self):return {'schema':'daemon.phoenix.delivery.v1','identity_file':'/root/protected/identity','known_hosts_file':'/root/protected/pins','targets':[{'name':'CTRL','address':None,'vmid':None},{'name':'HOST-A','address':'192.168.80.31','vmid':None},{'name':'GUEST-A','address':'192.168.80.32','vmid':540}],'query_peer':'192.168.80.33'}
 def probe(self):return {'submitted':True,'probe_id':'a'*32,'started_at':990,'expected_hostname':'host-a.example.invalid'}
 def rows(self):return [{'name':'HOST-A','state':'healthy','delivery_probe':self.probe()}]
 def good(self):return {'state':'verified','indexed_count':1,'source_identity_matched':True,'partial':False,'observed_paths':['host-log']}
 def prepared(self):
  rows=self.rows();d.prepare_delivery(rows,{},1000);return rows
 def test_expected_source_cohort_and_private_only_policy(self):
  cfg=d.validate_config(self.config());self.assertEqual(d.peers(cfg),['192.168.80.31','192.168.80.32','192.168.80.33']);self.assertIn('IPAddressDeny=any\n',d.policy(cfg));self.assertNotIn('0.0.0.0',d.policy(cfg))
 def test_duplicate_source_public_peer_or_local_guest_is_rejected(self):
  for update in ['duplicate','public','guest']:
   cfg=self.config()
   if update=='duplicate':cfg['targets'][1]['name']='CTRL'
   elif update=='public':cfg['query_peer']='203.0.113.1'
   else:cfg['targets'][0]['vmid']=540
   with self.assertRaises(ValueError):d.validate_config(cfg)
 def test_ssh_has_no_ambient_agent_config_or_forwarding_fallback(self):
  a=d.ssh(self.config(),'192.168.80.31',['python3','-c',d.READ]);self.assertIn('/dev/null',a);self.assertIn('IdentityAgent=none',a);self.assertIn('ClearAllForwardings=yes',a);self.assertIn('StrictHostKeyChecking=yes',a)
 def test_unregistered_peer_is_not_contacted(self):
  with self.assertRaises(ValueError):d.ssh(self.config(),'192.168.80.99',['id'])
 def test_invalid_clock_and_stale_probes_never_prepare_a_verified_result(self):
  for value in [True,None,float('nan'),float('inf'),-1,1001,'990']:
   rows=self.rows();rows[0]['delivery_probe']['started_at']=value;self.assertFalse(d.prepare_delivery(rows,{},1000));self.assertNotEqual(rows[0]['delivery']['state'],'verified')
 def test_malformed_probe_does_not_discard_other_hosts(self):
  for bad in [None,[],{'submitted':True,'started_at':{}},{'submitted':True,'started_at':990,'probe_id':None}]:
   rows=[{'name':'BAD','state':'healthy','delivery_probe':bad},*self.rows()];pending=d.prepare_delivery(rows,{},1000);self.assertEqual(set(pending),{'HOST-A'})
 def test_only_complete_matching_prior_verification_is_cached(self):
  good={**self.good(),'probe_id':'a'*32,'started_at':990,'last_verified_at':995};old={'hosts':[{'name':'HOST-A','delivery':good}]};rows=self.rows();self.assertFalse(d.prepare_delivery(rows,old,1000));self.assertTrue(rows[0]['delivery']['cached'])
  for changes in [{'partial':True},{'source_identity_matched':False},{'last_verified_at':1001},{'indexed_count':True},{'observed_paths':[{}]}]:
   prior={**good,**changes};rows=self.rows();self.assertIn('HOST-A',d.prepare_delivery(rows,{'hosts':[{'name':'HOST-A','delivery':prior}]},1000))
 def test_missing_or_partial_query_cannot_be_verified(self):
  for found in [{**self.good(),'partial':True},{**self.good(),'source_identity_matched':False}, {'state':'verified'},None]:
   rows=self.prepared();d.finish_delivery(rows,{'checked_at':999,'sources':{'HOST-A':found}},1000);self.assertEqual(rows[0]['state'],'review');self.assertNotEqual(rows[0]['delivery']['state'],'verified')
 def test_future_or_old_query_clock_cannot_be_verified(self):
  for stamp in [1001,900,True,None,float('nan')]:
   rows=self.prepared();d.finish_delivery(rows,{'checked_at':stamp,'sources':{'HOST-A':self.good()}},1000);self.assertEqual(rows[0]['state'],'review')
 def test_complete_query_passes_and_does_not_accept_extra_keys(self):
  rows=self.prepared();found={**self.good(),'probe_id':'poison','started_at':0,'last_verified_at':0,'raw_message':'not-forwarded'};d.finish_delivery(rows,{'checked_at':999,'sources':{'HOST-A':found}},1000);r=rows[0]['delivery'];self.assertEqual(rows[0]['state'],'healthy');self.assertEqual(r['probe_id'],'a'*32);self.assertEqual(r['started_at'],990);self.assertEqual(r['last_verified_at'],999);self.assertNotIn('raw_message',r)
 def test_zero_hits_inside_indexing_grace_are_pending(self):
  rows=self.prepared();d.finish_delivery(rows,{'checked_at':999,'sources':{'HOST-A':{'state':'unverified','indexed_count':0,'partial':False,'source_identity_matched':False,'observed_paths':[]}}},1000);self.assertEqual(rows[0]['delivery']['state'],'pending');self.assertEqual(rows[0]['state'],'review')
 def test_incomplete_zero_hit_result_does_not_receive_grace(self):
  rows=self.prepared();d.finish_delivery(rows,{'checked_at':999,'sources':{'HOST-A':{'state':'unverified','indexed_count':0,'partial':True}}},1000);self.assertEqual(rows[0]['delivery']['state'],'unverified')
 def test_bad_result_does_not_hide_another_source(self):
  rows=[*self.prepared(),{'name':'HOST-B','state':'healthy','collection_state':'healthy','delivery':{'state':'pending','started_at':990}}];d.finish_delivery(rows,{'checked_at':999,'sources':{'HOST-A':None,'HOST-B':self.good()}},1000);self.assertEqual([x['state'] for x in rows],['review','healthy'])
 def test_malformed_paths_cannot_crash_whole_cohort(self):
  rows=self.prepared();d.finish_delivery(rows,{'checked_at':999,'sources':{'HOST-A':{**self.good(),'observed_paths':[{}]}}},1000);self.assertEqual(rows[0]['state'],'review')
 def test_collector_rejects_untyped_or_future_host_observation(self):
  cfg=self.config();target=cfg['targets'][1]
  for stamp in [True,1001]:
   def run(*args,**kw):return types.SimpleNamespace(returncode=0,stdout=json.dumps({'state':'healthy','observed_at':stamp}))
   row=d.collect(cfg,target,run,lambda:1000);self.assertNotEqual(row['state'],'healthy')
 def test_guest_wrapper_accepts_true_or_numeric_one_and_rejects_truncation(self):
  cfg=self.config();target=cfg['targets'][2];receipt={'state':'healthy','observed_at':999}
  for flag in [True,1]:
   run=lambda *a,**k:types.SimpleNamespace(returncode=0,stdout=json.dumps({'exitcode':0,'exited':flag,'out-data':json.dumps(receipt)}));self.assertEqual(d.collect(cfg,target,run,lambda:1000)['state'],'healthy')
  run=lambda *a,**k:types.SimpleNamespace(returncode=0,stdout=json.dumps({'exitcode':0,'exited':True,'out-truncated':True,'out-data':json.dumps(receipt)}));self.assertEqual(d.collect(cfg,target,run,lambda:1000)['state'],'unavailable')
 def test_actual_writer_keeps_private_group_readable_mode(self):
  with tempfile.TemporaryDirectory() as temp:
   p=pathlib.Path(temp)/'current.json'
   with patch.object(d,'STATE',p):d.write({'available':False,'observed_at':1})
   self.assertEqual(p.stat().st_mode&0o777,0o640);self.assertFalse(json.loads(p.read_text())['available'])
class UnconfiguredLifecycle(unittest.TestCase):
 def test_unconfigured_attempt_never_fabricates_an_observation_or_uses_transport(self):
  with tempfile.TemporaryDirectory() as temp:
   root=pathlib.Path(temp);output=root/'current.json'
   with patch.object(d,'STATE',output),patch.object(d,'CONFIG',root/'absent.json'),patch.object(d,'load_config') as transport,patch('builtins.print'):d.main()
   value=json.loads(output.read_text());transport.assert_not_called();self.assertIsNone(value['observed_at']);self.assertIs(value['available'],False);self.assertEqual(value['state'],'unconfigured');self.assertGreater(value['attempted_at'],0)
class StrictSourceJSON(unittest.TestCase):
 def test_nonfinite_fields_are_rejected_anywhere_in_source(self):
  for value in ['NaN','Infinity','-Infinity','1e9999']:
   with self.assertRaises(ValueError):d.strict_loads('{"metadata":{"value":'+value+'}}')
 def test_normal_fractional_observation_is_supported(self):
  self.assertEqual(d.strict_loads('{"observed_at":1000.25}'),{'observed_at':1000.25})
if __name__=='__main__':unittest.main()
