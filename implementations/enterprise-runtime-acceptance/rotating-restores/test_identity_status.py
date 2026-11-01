import copy,json,unittest
from restore_identity_status import attach,CHECKS
class IdentityStatus(unittest.TestCase):
 def fixture(self):
  status={'available':True,'state':'healthy','profiles':[{'id':'ctrl','current':True}]};native={'run_id':'owned','backup_created_at':500,'started_at':900,'finished_at':980,'state':'verified','cleanup':'temporary_vm_removed','network_disconnected':True,'onboot_disabled':True};receipt={'run_id':'owned','backup_created_at':500,'observed_at':950,'passed':True,'checks':dict.fromkeys(CHECKS,True)};receipt['checks']['key_material_returned']=False;return status,receipt,{'ctrl':native}
 def test_exact_accepted_copy_is_verified(self):
  s,r,h=self.fixture();out=attach(s,r,h,{},1000);self.assertEqual(out['profiles'][0]['identity_recovery']['state'],'verified');self.assertEqual(out['state'],'healthy');self.assertNotIn('identity_recovery',s['profiles'][0])
 def test_other_run_cannot_verify_current_copy(self):
  s,r,h=self.fixture();r['run_id']='other';self.assertEqual(attach(s,r,h,{},1000)['profiles'][0]['identity_recovery']['state'],'unverified')
 def test_other_backup_cannot_verify_current_copy(self):
  s,r,h=self.fixture();r['backup_created_at']=499;self.assertEqual(attach(s,r,h,{},1000)['state'],'attention')
 def test_cleanup_is_required(self):
  s,r,h=self.fixture();h['ctrl']['cleanup']='pending';self.assertEqual(attach(s,r,h,{},1000)['state'],'attention')
 def test_isolation_is_required(self):
  s,r,h=self.fixture();h['ctrl']['network_disconnected']=False;self.assertEqual(attach(s,r,h,{},1000)['state'],'attention')
 def test_failure_stays_visible(self):
  s,r,h=self.fixture();r['checks']['key_pair_matches']=False;out=attach(s,r,h,{},1000);self.assertEqual(out['profiles'][0]['identity_recovery']['state'],'failed');self.assertEqual(out['state'],'attention')
 def test_extra_fields_are_never_forwarded(self):
  s,r,h=self.fixture();r['credential']='EXCLUDED_FIXTURE';r['checks']['extra']='EXCLUDED_FIXTURE';out=attach(s,r,h,{},1000);self.assertNotIn('EXCLUDED_FIXTURE',json.dumps(out));self.assertNotIn('run_id',out['profiles'][0]['identity_recovery'])
 def test_future_and_expired_receipts_are_not_current(self):
  for age in [-100,36*86400]:
   s,r,h=self.fixture();self.assertEqual(attach(s,r,h,{},950+age)['profiles'][0]['identity_recovery']['state'],'unverified')
 def test_missing_check_is_not_a_pass(self):
  s,r,h=self.fixture();r['checks'].pop(CHECKS[0]);self.assertEqual(attach(s,r,h,{},1000)['profiles'][0]['identity_recovery']['state'],'failed')
if __name__=='__main__':unittest.main()
