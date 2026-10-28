import copy,unittest
from automation_probe import boot_recovery_evidence,archive_sync_evidence
class Evidence(unittest.TestCase):
 def boot(self):
  return {'available':True,'observed_at':1000,'state':'healthy','policy':{'reboots_allowed':False,'force_stop_allowed':False,'quorum_changes_allowed':False},'checks':[{'vmid':v,'name':'Enterprise-'+str(v),'state':'running','message':'Running','action':'none','observed_power':'running'} for v in [100,501,521,522,523,525,529,531,532,540,541]],'events':[]}
 def archive(self):return {'available':True,'observed_at':1000,'state':'healthy','exit_status':0,'source_verified':True,'last_completion_at':1000,'message':'Archive completed','cadence_seconds':900}
 def test_valid_boot_receipt(self):self.assertTrue(boot_recovery_evidence(self.boot(),1001)['available'])
 def test_stale_boot_is_unknown(self):self.assertFalse(boot_recovery_evidence(self.boot(),1200)['available'])
 def test_future_boot_is_unknown(self):self.assertFalse(boot_recovery_evidence(self.boot(),999)['available'])
 def test_missing_guest_is_not_complete(self):
  v=self.boot();v['checks'].pop();self.assertFalse(boot_recovery_evidence(v,1001)['available'])
 def test_range_guest_rejected(self):
  v=self.boot();v['checks'][0]['vmid']=610;self.assertFalse(boot_recovery_evidence(v,1001)['available'])
 def test_unsafe_policy_rejected(self):
  v=self.boot();v['policy']['quorum_changes_allowed']=True;self.assertFalse(boot_recovery_evidence(v,1001)['available'])
 def test_healthy_cannot_hide_waiting_guest(self):
  v=self.boot();v['checks'][0]['state']='waiting_for_storage';self.assertFalse(boot_recovery_evidence(v,1001)['available'])
 def test_in_progress_partial_receipt_is_explicit(self):
  v=self.boot();v.update(state='checking',checks=v['checks'][:1]);self.assertEqual(boot_recovery_evidence(v,1001)['state'],'checking')
 def test_arbitrary_fields_are_not_forwarded(self):
  v=self.boot();v['raw_log']='opaque diagnostic';v['checks'][0]['raw_log']='opaque diagnostic';r=boot_recovery_evidence(v,1001);self.assertNotIn('raw_log',r);self.assertNotIn('raw_log',r['checks'][0])
 def test_valid_archive_completion(self):self.assertTrue(archive_sync_evidence(self.archive(),1001)['available'])
 def test_healthy_requires_verified_mount(self):
  v=self.archive();v['source_verified']=False;self.assertFalse(archive_sync_evidence(v,1001)['available'])
 def test_healthy_requires_matching_completion_time(self):
  v=self.archive();v['last_completion_at']=900;self.assertFalse(archive_sync_evidence(v,1001)['available'])
 def test_copy_in_progress_is_not_labeled_completed(self):
  v=self.archive();v.update(state='copying',last_completion_at=None);r=archive_sync_evidence(v,1001);self.assertEqual(r['state'],'copying');self.assertIsNone(r['last_completion_at'])
 def test_stale_archive_rejected(self):self.assertFalse(archive_sync_evidence(self.archive(),4000)['available'])
 def test_archive_arbitrary_fields_not_forwarded(self):
  v=self.archive();v['raw_log']='opaque diagnostic';self.assertNotIn('raw_log',archive_sync_evidence(v,1001))
if __name__=='__main__':unittest.main()
