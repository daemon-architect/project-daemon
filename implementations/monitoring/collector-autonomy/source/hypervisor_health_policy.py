"""Validate native Proxmox quorum against an explicitly configured node set."""
import re
class ClusterPolicyError(AssertionError): pass

def validate_cluster(rows, expected_nodes, local_name):
    def need(value, message):
        if not value: raise ClusterPolicyError(message)
    need(isinstance(expected_nodes,list) and bool(expected_nodes),'Expected cluster membership is not configured')
    need(all(isinstance(n,str) and re.fullmatch(r'[a-z][a-z0-9-]{0,62}',n) for n in expected_nodes),'Invalid configured cluster membership')
    expected=set(expected_nodes)
    need(len(expected)==len(expected_nodes) and local_name in expected,'Local identity or configured membership mismatch')
    need(isinstance(rows,list),'Native cluster status unavailable')
    cluster=[r for r in rows if isinstance(r,dict) and r.get('type')=='cluster']
    nodes=[r for r in rows if isinstance(r,dict) and r.get('type')=='node']
    need(len(cluster)==1 and cluster[0].get('quorate')==1,'Native cluster is not quorate')
    need(cluster[0].get('nodes')==len(expected),'Native node count differs from configured membership')
    names=[r.get('name') for r in nodes]
    need(len(nodes)==len(expected) and len(set(names))==len(names) and set(names)==expected,'Observed membership differs from configured membership')
    need(all(r.get('online')==1 for r in nodes),'A configured cluster node is offline')
    local=[r for r in nodes if r.get('local')==1]
    need(len(local)==1 and local[0].get('name')==local_name,'Native local-node identity mismatch')
    return True
