import copy,unittest
from hypervisor_health_policy import validate_cluster,ClusterPolicyError
BASE=[{'type':'cluster','name':'DAEMON','quorate':1,'nodes':1},{'type':'node','name':'forge-01','online':1,'local':1}]
class ClusterTests(unittest.TestCase):
    def test_single_node_native_quorum_is_valid(self):self.assertTrue(validate_cluster(BASE,['forge-01'],'forge-01'))
    def test_quorum_is_never_overridden(self):
        rows=copy.deepcopy(BASE);rows[0]['quorate']=0
        with self.assertRaises(ClusterPolicyError):validate_cluster(rows,['forge-01'],'forge-01')
    def test_offline_node_fails(self):
        rows=copy.deepcopy(BASE);rows[1]['online']=0
        with self.assertRaises(ClusterPolicyError):validate_cluster(rows,['forge-01'],'forge-01')
    def test_unexpected_node_fails(self):
        rows=copy.deepcopy(BASE);rows.append({'type':'node','name':'unexpected','online':1,'local':0})
        with self.assertRaises(ClusterPolicyError):validate_cluster(rows,['forge-01'],'forge-01')
    def test_missing_membership_is_fail_closed(self):
        for expected in [None,[],['forge-01','forge-01']]:
            with self.subTest(expected=expected),self.assertRaises(ClusterPolicyError):validate_cluster(BASE,expected,'forge-01')
    def test_foreign_local_identity_fails(self):
        with self.assertRaises(ClusterPolicyError):validate_cluster(BASE,['forge-01'],'another-host')
    def test_missing_or_duplicate_native_cluster_record_fails(self):
        for rows in [BASE[1:],BASE+[BASE[0]]]:
            with self.assertRaises(ClusterPolicyError):validate_cluster(rows,['forge-01'],'forge-01')
    def test_explicit_multi_node_policy_requires_every_node(self):
        rows=copy.deepcopy(BASE);rows[0]['nodes']=2;rows.append({'type':'node','name':'peer-a','online':1,'local':0})
        self.assertTrue(validate_cluster(rows,['forge-01','peer-a'],'forge-01'))
        rows[-1]['online']=0
        with self.assertRaises(ClusterPolicyError):validate_cluster(rows,['forge-01','peer-a'],'forge-01')
if __name__=='__main__':unittest.main()
