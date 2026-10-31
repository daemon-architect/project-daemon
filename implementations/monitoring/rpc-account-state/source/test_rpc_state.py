import unittest
from rpc_state import guard,UnsafeState

def facts():return {'uid':32,'gid':32,'group_id':32,'home':'/var/lib/rpcbind','locked':True,'noninteractive':True,'local_filesystem':True,'parents_safe':True,'mount_entry':False,'package_installed':True,'rpc_units_disabled':True,'directory_state':'missing','rule_state':'missing'}
class RpcPolicyTests(unittest.TestCase):
    def test_only_verified_missing_state_needs_creation(self):self.assertTrue(guard(facts()))
    def test_compliant_state_is_idempotent(self):
        d=facts();d.update(directory_state='compliant',rule_state='matches');self.assertFalse(guard(d))
    def test_identity_or_home_drift_stops(self):
        for key,value in [('uid',0),('gid',1000),('home','/other')]:
            d=facts();d[key]=value
            with self.subTest(key=key),self.assertRaises(UnsafeState):guard(d)
    def test_interactive_or_unlocked_account_stops(self):
        for key in ['locked','noninteractive']:
            d=facts();d[key]=False
            with self.subTest(key=key),self.assertRaises(UnsafeState):guard(d)
    def test_network_storage_mount_or_unsafe_parent_stops(self):
        for key,value in [('local_filesystem',False),('mount_entry',True),('parents_safe',False)]:
            d=facts();d[key]=value
            with self.subTest(key=key),self.assertRaises(UnsafeState):guard(d)
    def test_rpc_activation_change_stops(self):
        d=facts();d['rpc_units_disabled']=False
        with self.assertRaises(UnsafeState):guard(d)
    def test_existing_file_or_unknown_rule_is_not_overwritten(self):
        for key,value in [('directory_state','unsafe'),('rule_state','differs')]:
            d=facts();d[key]=value
            with self.subTest(key=key),self.assertRaises(UnsafeState):guard(d)
    def test_boolean_and_group_mapping_must_be_exact(self):
        for key,value in [('locked',1),('group_id',0)]:
            d=facts();d[key]=value
            with self.subTest(key=key),self.assertRaises(UnsafeState):guard(d)
if __name__=='__main__':unittest.main()
