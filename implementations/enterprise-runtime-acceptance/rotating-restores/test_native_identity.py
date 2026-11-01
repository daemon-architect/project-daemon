import json,pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).parent))
import controller_identity_recovery as m
class NativeIdentity(unittest.TestCase):
 def report(self):return {'run_id':'owned-test','profile':'ctrl','source_vmid':523,'test_name':'VERIFY-CTRL','started_at':100,'deadline':200,'backup_created_at':90,'network_disconnected':True,'onboot_disabled':True}
 def data(self):return {**{k:True for k in m.CHECKS},'key_material_returned':False}
 def config(self):return {'name':'VERIFY-CTRL','description':'enterprise-restore-assurance:owned-test','onboot':0}
 def test_only_fixed_controller_source_is_read(self):
  calls=[]
  def command(args,timeout):calls.append(args);return json.dumps({'exitcode':0,'out-data':json.dumps({'digest':'0'*64})})
  self.assertEqual(m.current_reference(command,{'id':'ctrl','source_vmid':523}),'0'*64);self.assertEqual(calls[0][3],'523')
 def test_another_source_is_refused_before_execution(self):
  for p in [{'id':'log','source_vmid':521},{'id':'ctrl','source_vmid':524},{'id':'ctrl','source_vmid':523,'inspection_transport':'serial'}]:
   with self.assertRaises(m.IdentityRefused):m.current_reference(lambda *a:self.fail('Unexpected execution'),p)
 def test_truncated_nonzero_and_nonjson_response_are_refused(self):
  for v in [{'exitcode':1,'out-data':'{}'},{'exitcode':0,'out-truncated':True,'out-data':'{}'},{'exitcode':0,'out-data':'not-json'}]:
   with self.assertRaises(m.IdentityRefused):m.decode(v)
 def test_only_an_owned_nic_free_nonbooting_copy_is_accepted(self):
  c=self.config();r=self.report();self.assertTrue(m.owned_isolated(c,{'test_vmid':9910},r))
  for changes in [{'net0':'virtio'},{'onboot':1},{'description':'different'},{'name':'production'}]:self.assertFalse(m.owned_isolated({**c,**changes},{'test_vmid':9910},r))
  self.assertFalse(m.owned_isolated(c,{'test_vmid':523},r))
 def test_reference_stays_out_of_receipt(self):
  d=m.receipt(self.data(),self.report(),150);self.assertTrue(d['passed']);self.assertTrue(d['native_rotation_integrated']);self.assertNotIn('digest',json.dumps(d));self.assertFalse(d['checks']['key_material_returned'])
 def test_one_failed_boolean_is_a_failed_result(self):
  d=self.data();d['key_pair_matches']=False;self.assertFalse(m.receipt(d,self.report(),150)['passed'])
 def test_missing_extra_or_nonboolean_fields_are_refused(self):
  for d in [{k:v for k,v in self.data().items() if k!='key_pair_matches'},{**self.data(),'unexpected':'not-forwarded'},{**self.data(),'key_pair_matches':1},{**self.data(),'key_material_returned':True}]:
   with self.assertRaises(m.IdentityRefused):m.receipt(d,self.report(),150)
 def test_result_outside_owned_lease_is_refused(self):
  for at in [99,201]:
   with self.assertRaises(m.IdentityRefused):m.receipt(self.data(),self.report(),at)
 def test_script_accepts_only_a_fixed_reference_digest(self):
  for x in [None,'bad',"';import os"]:
   with self.assertRaises(m.IdentityRefused):m.guest_script(x)
  compile(m.guest_script('0'*64),'test','exec')
if __name__=='__main__':unittest.main()
