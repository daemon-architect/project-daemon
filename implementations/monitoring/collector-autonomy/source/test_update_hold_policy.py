import pathlib, tempfile, unittest
from update_hold_policy import INSTALLATION_TIMERS, installation_policy

class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.temp.name)
    def tearDown(self): self.temp.cleanup()
    def test_config_defaults_to_held(self):
        self.assertTrue(installation_policy({}, self.root)['held'])
    def test_explicit_release_with_no_markers(self):
        self.assertFalse(installation_policy({'maintenance_hold': False}, self.root)['held'])
    def test_each_installer_marker_keeps_permission_closed(self):
        for name in INSTALLATION_TIMERS:
            with self.subTest(name=name):
                p = self.root / name; p.touch()
                value = installation_policy({'maintenance_hold': False}, self.root)
                self.assertTrue(value['held']); self.assertEqual(value['installation_holds'], [name])
                p.unlink()
    def test_observer_marker_is_not_installation_policy(self):
        (self.root / 'daemon-internet-update-control.timer').touch()
        self.assertFalse(installation_policy({'maintenance_hold': False}, self.root)['held'])
    def test_broken_symlink_does_not_release_hold(self):
        p = self.root / INSTALLATION_TIMERS[0]; p.symlink_to(self.root / 'missing')
        self.assertTrue(installation_policy({'maintenance_hold': False}, self.root)['held'])
    def test_manual_hold_survives_marker_removal(self):
        self.assertTrue(installation_policy({'maintenance_hold': True}, self.root)['held'])
    def test_hold_check_is_read_only(self):
        for name in INSTALLATION_TIMERS: (self.root / name).write_text('retained')
        before = {p.name: p.read_bytes() for p in self.root.iterdir()}
        installation_policy({'maintenance_hold': False}, self.root)
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.root.iterdir()})
if __name__ == '__main__': unittest.main()
