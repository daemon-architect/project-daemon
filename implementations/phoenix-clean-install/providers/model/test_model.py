import importlib.machinery,importlib.util,pathlib,sys,unittest
B=pathlib.Path(__file__).parent/'payload';sys.path[:0]=[str(B/'usr/local/sbin'),str(B/'usr/local/lib/daemon')]
loader=importlib.machinery.SourceFileLoader('restored_model',str(B/'usr/local/sbin/daemon-phoenix-model'));spec=importlib.util.spec_from_loader(loader.name,loader);model=importlib.util.module_from_spec(spec);loader.exec_module(model)
class EvidenceContracts(unittest.TestCase):
 def test_missing_inputs_never_claim_current_coverage(self):
  r=model.build({},1000000);self.assertEqual(len(r['sources']),11);self.assertTrue(all(s['status']=='unknown' for s in r['sources']));self.assertFalse(r['limits']['actions_enabled'])
 def test_stale_service_cannot_refresh_known_reachability(self):
  d={'observed_at':1,'services':[{'id':'test','name':'Test','reachable':True,'environment':'enterprise'}]};r=model.build({'services':d},1000000);node=next(x for x in r['nodes'] if x['id']=='service:test');self.assertEqual(node['status'],'unknown')
 def test_retained_storage_and_compute_edges_use_observed_providers(self):
  d={'observed_at':1000000,'guests':[{'vmid':701,'name':'Test','node':'forge-01','status':'running','interfaces':[{'vlan':60}],'config':{'scsi0':'test-store:vm-701-disk-0'}}],'storage':[{'storage':'test-store','active':True,'config':{'server':'192.168.80.13'}}]};r=model.build({'inventory':d},1000000);edges={(x['from'],x['to'],x['kind']) for x in r['edges']};self.assertIn(('host:caladan','storage:test-store','storage provider'),edges);self.assertIn(('storage:test-store','vm:701','disk'),edges);self.assertIn(('host:forge','vm:701','compute'),edges)
 def test_incomplete_backup_proof_does_not_become_verified(self):
  from hypervisor_backup_view import backup_status
  self.assertEqual(backup_status({'success':True,'encrypted':True},True)[0],'unknown')
 def test_failed_probe_never_claims_full_operator_path_pass(self):
  r=model.build({},1000000,[{'id':'phoenix','status':'failed'}]);p=next(p for p in r['paths'] if p['id']=='operator');self.assertEqual(p['status'],'failed');self.assertIn('Mac/WG1-originated',p['detail'])

case_loader=importlib.machinery.SourceFileLoader('restored_cases',str(B/'usr/local/sbin/daemon-phoenix-cases'));case_spec=importlib.util.spec_from_loader(case_loader.name,case_loader);cases=importlib.util.module_from_spec(case_spec);case_loader.exec_module(cases)
class CorrelationContracts(unittest.TestCase):
 def event(self,**kw):
  return {'time':1000000,'source':'192.0.2.10','destination':'198.51.100.20','source_port':43000,'destination_port':443,'transport':'tcp','community_id':'','kind':'alert','resolved_addresses':[],**kw}
 def test_wrong_source_port_does_not_match_same_endpoints(self):self.assertIsNone(cases.matching_context(self.event(),self.event(source_port=43001)))
 def test_exact_flow_is_time_bounded(self):
  self.assertIn('five-tuple',cases.matching_context(self.event(),self.event(time=999950)));self.assertIsNone(cases.matching_context(self.event(),self.event(time=999900)))
 def test_dns_is_context_only_and_requires_same_client_and_resolved_address(self):
  dns=self.event(kind='dns',source_port=53000,destination='192.0.2.53',resolved_addresses=['198.51.100.20'],time=999800);self.assertIn('not proof of causality',cases.matching_context(self.event(),dns));self.assertIsNone(cases.matching_context(self.event(source='192.0.2.11'),dns))
 def test_no_source_samples_is_not_verified_security_coverage(self):
  r=cases.build({},{},{},{},{},1000000);self.assertEqual(r['cases'],[]);self.assertEqual(len(r['sources']),3);self.assertTrue(all(not s['current'] for s in r['sources']))

if __name__=='__main__':unittest.main()
