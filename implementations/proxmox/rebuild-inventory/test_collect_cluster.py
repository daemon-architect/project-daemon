import json
import unittest
from unittest.mock import patch
import collect_cluster

class InventoryTests(unittest.TestCase):
    def test_secrets_notes_addresses_and_mapping_paths_are_excluded(self):
        calls=[]
        def get(path,*args):
            calls.append(path)
            if path=='/nodes':return [{'node':'test-node','status':'online'}]
            if path.endswith('/version'):return {'version':'test','release':'test'}
            if path.endswith('/network'):return [{'iface':'bond0','type':'bond','slaves':'eth0 eth1','address':'DO_NOT_EXPORT'}]
            if path=='/storage':return [{'storage':'local','type':'dir','path':'DO_NOT_EXPORT','password':'DO_NOT_EXPORT'}]
            if path=='/cluster/resources':return [{'vmid':1,'node':'test-node','type':'qemu','status':'stopped','name':'TEST'}]
            if path.endswith('/config'):return {'description':'DO_NOT_EXPORT','cipassword':'DO_NOT_EXPORT','sshkeys':'DO_NOT_EXPORT','net0':'virtio=DO_NOT_EXPORT,bridge=vmbr0,tag=80','scsi0':'local:DO_NOT_EXPORT,size=8G','virtiofs0':'DO_NOT_EXPORT'}
            raise AssertionError(path)
        with patch.object(collect_cluster,'get',side_effect=get):r=collect_cluster.collect()
        self.assertNotIn('DO_NOT_EXPORT',json.dumps(r))
        self.assertEqual(r['guests'][0]['disks'][0]['storage'],'local')
        self.assertEqual(r['guests'][0]['external_directory_mapping_count'],1)
        self.assertEqual(r['nodes'][0]['interfaces'][0]['slaves'],'eth0 eth1')
        self.assertFalse(any('/agent/' in p for p in calls))
    def test_rejects_invalid_node_path(self):
        with patch.object(collect_cluster,'get',return_value=[{'node':'../invalid'}]):
            with self.assertRaises(ValueError):collect_cluster.collect()
if __name__=='__main__':unittest.main()
