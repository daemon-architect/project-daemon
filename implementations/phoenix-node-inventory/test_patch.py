import ast
import unittest
from pathlib import Path
from patch import HELPERS, patch

class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.ns = {'Path': Path}
        exec(HELPERS, self.ns)
    def test_each_node_config(self):
        for node in ('forge-01', 'forge-02'):
            self.assertEqual(str(self.ns['inventory_config_path']({'node': node}, 'qemu', 523)), '/etc/pve/nodes/' + node + '/qemu-server/523.conf')
    def test_agent_routes_to_owner(self):
        self.assertEqual(self.ns['inventory_agent_command']({'node':'forge-02','vmid':900})[2], '/nodes/forge-02/qemu/900/agent/network-get-interfaces')
    def test_untrusted_nodes_rejected(self):
        for node in (None, '../forge-01', 'other-host'):
            with self.assertRaises(ValueError):
                self.ns['inventory_agent_command']({'node':node,'vmid':900})
    def test_invalid_identity_rejected(self):
        with self.assertRaises(ValueError):
            self.ns['inventory_config_path']({'node':'forge-02'}, 'qemu', '../900')
    def test_transform_preserves_filter_and_timeout(self):
        embedded = """from pathlib import Path
path = Path('/etc/pve/nodes/forge-01') / ('qemu-server' if kind == 'qemu' else 'lxc') / (str(vmid) + '.conf')
def observe_addresses(g):
    if g.get('status') != 'running': return
    p = subprocess.run(['qm', 'guest', 'cmd', str(g['vmid']), 'network-get-interfaces'], timeout=5, check=True)
    interfaces = json.loads(p.stdout)
safe_fields = ('cores', 'memory')
"""
        result = patch('PROXMOX_READ_SCRIPT = '+repr(embedded)+'\n')
        script = ast.literal_eval(ast.parse(result).body[0].value)
        self.assertIn('timeout=5', script)
        self.assertIn("safe_fields = ('cores', 'memory')", script)
        self.assertIn("json.loads(p.stdout)['result']", script)
        with self.assertRaises(ValueError): patch(result)
if __name__ == '__main__': unittest.main()
