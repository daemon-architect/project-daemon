import copy
import unittest
import compare_switch as c


def fixture():
    return {'bridges': [{'name': 'core', 'vlan-filtering': True}],
            'ports': [{'bridge': 'core', 'interface': 'ether1', 'pvid': '80', 'hw': True}],
            'vlans': [{'bridge': 'core', 'vlan-ids': ['80'], 'tagged': ['core', 'ether1']}],
            'bonds': [], 'logging': [{'topics': ['warning', 'info'], 'action': 'tls'}],
            'interfaces': [{'name': 'ether1', 'running': True}],
            'resource': [{'version': '7.25.1'}], 'update': [{'installed-version': '7.25.1'}]}


class Policy(unittest.TestCase):
    def test_same_intent(self):
        a = fixture(); b = copy.deepcopy(a); b['vlans'][0]['tagged'].reverse()
        self.assertTrue(c.compare(a, b, '7.25.1')['accepted'])

    def test_changed_vlan_rejected(self):
        a = fixture(); b = copy.deepcopy(a); b['ports'][0]['pvid'] = '20'
        self.assertFalse(c.compare(a, b, '7.25.1')['accepted'])

    def test_missing_carrier_rejected(self):
        a = fixture(); b = copy.deepcopy(a); b['interfaces'][0]['running'] = False
        self.assertFalse(c.compare(a, b, '7.25.1')['accepted'])

    def test_missing_section_rejected(self):
        a = fixture(); b = copy.deepcopy(a); del b['ports']
        with self.assertRaises(ValueError): c.compare(a, b, '7.25.1')

    def test_empty_baseline_rejected(self):
        a = fixture(); a['bridges'] = []
        with self.assertRaises(ValueError): c.compare(a, fixture(), '7.25.1')

    def test_empty_carrier_baseline_rejected(self):
        a = fixture(); a['interfaces'] = []
        with self.assertRaises(ValueError): c.compare(a, fixture(), '7.25.1')

    def test_installed_update_disagreement_rejected(self):
        a = fixture(); b = copy.deepcopy(a); b['update'][0]['installed-version'] = '7.24.2'
        self.assertFalse(c.compare(a, b, '7.25.1')['accepted'])

    def test_dynamic_rows_ignored(self):
        a = fixture(); b = copy.deepcopy(a); b['ports'].append({'dynamic': True, 'interface': 'ether99'})
        self.assertTrue(c.compare(a, b, '7.25.1')['accepted'])

    def test_logging_change_rejected(self):
        a = fixture(); b = copy.deepcopy(a); b['logging'][0]['action'] = 'discard'
        self.assertFalse(c.compare(a, b, '7.25.1')['accepted'])

    def test_boolean_serialization(self):
        a = fixture(); b = copy.deepcopy(a); b['ports'][0]['hw'] = 'true'
        self.assertTrue(c.compare(a, b, '7.25.1')['accepted'])

    def test_target_required(self):
        with self.assertRaises(ValueError): c.compare(fixture(), fixture(), 'latest')

    def test_empty_snapshot_rejected(self):
        with self.assertRaises(ValueError): c.compare({}, {}, '7.25.1')

    def test_missing_configured_identity_rejected(self):
        a = fixture(); a['ports'] = [{}]
        with self.assertRaises(ValueError): c.compare(a, fixture(), '7.25.1')

    def test_dynamic_only_baseline_rejected(self):
        a = fixture(); a['bridges'][0]['dynamic'] = True
        with self.assertRaises(ValueError): c.compare(a, fixture(), '7.25.1')
