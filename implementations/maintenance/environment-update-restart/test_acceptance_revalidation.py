import copy,unittest
from acceptance_revalidation import validate
class Proof(unittest.TestCase):
 def setUp(self):
  self.b={'cerberus':{'boot':'original','wireguard_interfaces':5},'arrakis':{'boot_id':'original'},'caladan':{'boot_id':'original'}}
  nas={'boot_id':'new','pools_online':True,'locked_count':0,'automatic_unlock_ready':True,'critical_job_count':0,'resilver_active':False}
  self.c={'cerberus':{'boot':'new','dns_running':True,'filter_enabled':True,'wireguard_available':True,'wireguard_interfaces':5,'update_running':False,'firmware_worker_active':False},'relayx':100,'arrakis':copy.deepcopy(nas),'caladan':copy.deepcopy(nas)}
 def runproof(self,now=1000,observed=1000):return validate(self.b,self.c,now,observed,(899,901),float)
 def test_fresh_complete_observation_accepts(self):self.assertTrue(all(self.runproof().values()))
 def test_old_timestamp_cannot_be_relabelled(self):
  with self.assertRaises(ValueError):self.runproof(now=1301)
 def test_future_timestamp_holds(self):
  with self.assertRaises(ValueError):self.runproof(now=999)
 def test_unrebooted_nas_holds(self):
  self.c['caladan']['boot_id']='original'
  with self.assertRaises(ValueError):self.runproof()
 def test_missing_unlock_holds(self):
  self.c['arrakis']['automatic_unlock_ready']=False
  with self.assertRaises(ValueError):self.runproof()
 def test_resilver_holds(self):
  self.c['caladan']['resilver_active']=True
  with self.assertRaises(ValueError):self.runproof()
 def test_protected_interface_count_drift_holds(self):
  self.c['cerberus']['wireguard_interfaces']=4
  with self.assertRaises(ValueError):self.runproof()
 def test_unrelated_switch_boot_holds(self):
  self.c['relayx']=500
  with self.assertRaises(ValueError):self.runproof()
 def test_missing_target_holds(self):
  del self.c['arrakis']
  with self.assertRaises(ValueError):self.runproof()
if __name__=='__main__':unittest.main()
