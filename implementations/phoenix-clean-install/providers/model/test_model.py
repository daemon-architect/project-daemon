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
if __name__=='__main__':unittest.main()
