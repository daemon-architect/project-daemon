import copy,datetime,importlib.util,pathlib,sys,unittest
P=pathlib.Path(__file__).parent.parent/'payload/opt/daemon/phoenix/api';sys.path.insert(0,str(P));import restore_projection as m
class Projection(unittest.TestCase):
 def status(self):
  unit={'enabled':True,'active':True,'future_deadline':True,'next_at':1100};d={'schema_version':1,'available':True,'observed_at':1000,'state':'healthy','automation':{'healthy':True,'rotation':unit.copy(),'expiry_guard':unit.copy(),'guard_recent':True,'guard_checked_at':990},'profiles':[],'active':None,'schedule':'Native weekly rotation'}
  for ident,vmid in m.PROFILE_IDS.items():d['profiles'].append({'id':ident,'name':ident.upper(),'source_vmid':vmid,'current':True,'last_test':{'state':'verified','cleanup':'temporary_vm_removed','verified_at':950,'backup_created_at':800,'network_disconnected':True,'onboot_disabled':True,'checks':[{'name':'Local test','passed':True}]}})
  d['profiles'][1]['identity_recovery']={'available':True,'state':'verified','reason':'Verified current identity','scope':'Owned isolated copy','observed_at':940,'backup_created_at':800,'checks':{k:True for k in m.CHECKS},'key_material_returned':False}
  return d
 def inventory(self,d=None):return {'available':True,'status':'current','observed_at':datetime.datetime.fromtimestamp(1000,datetime.timezone.utc).isoformat(),'restore_assurance':self.status() if d is None else d}
 def test_complete_current_native_status_is_preserved(self):
  d=m.project(self.status(),1000);self.assertTrue(d['available']);self.assertEqual(d['state'],'healthy');self.assertEqual(len(d['profiles']),4);self.assertEqual(d['max_age_seconds'],180)
 def test_unknown_fields_never_cross_projection(self):
  d=self.status();d['unknown']='EXCLUDED_MARKER';d['profiles'][1]['identity_recovery']['unknown']='EXCLUDED_MARKER';d['profiles'][1]['last_test']['checks'][0]['unknown']='EXCLUDED_MARKER';import json;self.assertNotIn('EXCLUDED_MARKER',json.dumps(m.project(d,1000)))
 def test_input_is_not_mutated(self):
  d=self.status();before=copy.deepcopy(d);m.project(d,1000);self.assertEqual(d,before)
 def test_missing_unknown_duplicate_or_foreign_cohort_is_unavailable(self):
  for change in ['missing','duplicate','foreign']:
   d=self.status()
   if change=='missing':d['profiles'].pop()
   elif change=='duplicate':d['profiles'][0]=copy.deepcopy(d['profiles'][1])
   else:d['profiles'][0]['source_vmid']=999
   self.assertFalse(m.project(d,1000)['available'])
 def test_failed_or_missing_identity_never_stays_healthy(self):
  for value in [None,{}, {'available':True,'state':'verified','checks':{}}]:
   d=self.status();d['profiles'][1]['identity_recovery']=value;r=m.project(d,1000);self.assertEqual(r['state'],'attention');self.assertFalse(r['profiles'][1]['current'])
 def test_network_or_boot_leak_cannot_remain_current(self):
  for key in ['network_disconnected','onboot_disabled']:
   d=self.status();d['profiles'][0]['last_test'][key]=False;r=m.project(d,1000);self.assertEqual(r['state'],'attention');self.assertFalse(r['profiles'][0]['current'])
 def test_stale_future_or_nonfinite_native_clock_is_unavailable(self):
  for at in [819,1001,float('nan'),float('inf'),True]:
   d=self.status();d['observed_at']=at;self.assertFalse(m.project(d,1000)['available'])
 def test_completed_old_test_is_not_freshened_by_a_new_status(self):
  d=self.status();d['profiles'][0]['last_test']['verified_at']=1000-36*86400;r=m.project(d,1000);self.assertEqual(r['state'],'attention');self.assertFalse(r['profiles'][0]['current'])
 def test_guard_failure_remains_attention(self):
  d=self.status();d['automation']['guard_checked_at']=700;r=m.project(d,1000);self.assertFalse(r['automation']['healthy']);self.assertEqual(r['state'],'attention')
 def test_real_active_native_run_remains_checking(self):
  d=self.status();d['active']={'name':'ctrl','phase':'restoring','started_at':990};d['state']='checking';self.assertEqual(m.project(d,1000)['state'],'checking')
 def test_unbounded_or_foreign_active_run_is_unavailable(self):
  for value in [{'name':'foreign','phase':'restoring','started_at':990},{'name':'ctrl','phase':'restoring','started_at':-6000}]:
   d=self.status();d['active']=value;self.assertFalse(m.project(d,1000)['available'])
 def test_empty_provider_is_honestly_unavailable(self):self.assertFalse(m.from_inventory({},1000)['available'])
 def test_legacy_inventory_remains_supported_but_has_no_restore_proof(self):
  d=self.inventory();d.pop('restore_assurance');self.assertFalse(m.from_inventory(d,1000)['available'])
 def test_fresh_inventory_cannot_refresh_stale_native_evidence(self):
  d=self.status();d['observed_at']=800;self.assertFalse(m.from_inventory(self.inventory(d),1000)['available'])
 def test_retained_inventory_error_never_refreshes_old_pass(self):
  d=self.inventory();d['error']='Controlled transport failure';self.assertFalse(m.from_inventory(d,1000)['available'])
 def test_current_inventory_projection_passes(self):self.assertEqual(m.from_inventory(self.inventory(),1000)['state'],'healthy')
 def test_future_or_stale_inventory_is_unavailable(self):
  for at in [1001,800]:
   d=self.inventory();d['observed_at']=at;self.assertFalse(m.from_inventory(d,1000)['available'])
 def test_unknown_native_schema_is_unavailable(self):
  d=self.status();d['schema_version']=2;self.assertFalse(m.project(d,1000)['available'])
 def test_cleanup_attention_prevents_healthy_state(self):
  d=self.status();d['cleanup_attention']=True;self.assertEqual(m.project(d,1000)['state'],'attention')
if __name__=='__main__':unittest.main()
