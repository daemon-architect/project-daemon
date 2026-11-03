import contextlib
import copy
import importlib.util
import io
import json
import math
from pathlib import Path
import stat
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parents[2] / 'monitoring/collector-autonomy/source'))
import automation_targets as contract
import install
spec = importlib.util.spec_from_file_location('provider_observer', BASE / 'autonomy_observer.py')
observer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(observer)

LOCAL = {'name': 'CONTROLLER', 'address': None, 'timers': [], 'services': []}
REMOTE = {'name': 'REMOTE', 'address': '192.0.2.10', 'timers': [], 'services': [],
          'identity_file': '/protected/identity', 'known_hosts': '/protected/known_hosts'}

class Targets(unittest.TestCase):
    def target(self, **changes):
        value = copy.deepcopy(REMOTE)
        value.update(changes)
        return value

    def test_local_inventory_needs_no_ssh_identity(self):
        self.assertEqual(contract.validate_targets([LOCAL]), [LOCAL])

    def test_every_remote_inventory_needs_explicit_identity(self):
        for field in ['identity_file', 'known_hosts']:
            value = self.target()
            del value[field]
            with self.assertRaises(ValueError):contract.validate_targets([value])

    def test_unknown_command_fields_fail(self):
        with self.assertRaises(ValueError):contract.validate_targets([self.target(command='anything')])

    def test_duplicate_names_fail(self):
        with self.assertRaises(ValueError):contract.validate_targets([LOCAL, LOCAL])

    def test_invalid_addresses_fail(self):
        for address in ['8.8.8.8', '127.0.0.1', '169.254.1.2', '224.0.0.1', '0.0.0.0', 'host;command', True]:
            with self.subTest(address=address), self.assertRaises(ValueError):
                contract.validate_targets([self.target(address=address)])

    def test_guest_transport_is_integer_and_not_forced(self):
        for guest in [True, 0, -1, '101']:
            with self.assertRaises(ValueError):contract.validate_targets([self.target(guest_id=guest)])
        with self.assertRaises(ValueError):contract.validate_targets([self.target(guest_id=101, forced_probe=True)])
        self.assertEqual(contract.validate_targets([self.target(guest_id=101)])[0]['guest_id'], 101)

    def test_unit_names_are_data_with_strict_suffix(self):
        for units in [['bad;command.timer'], [{}], ['unit.service'], ['a.timer', 'a.timer']]:
            with self.assertRaises(ValueError):contract.validate_targets([self.target(timers=units)])

    def test_bad_schedule_exception_fails(self):
        with self.assertRaises(ValueError):contract.validate_targets([self.target(timer_exceptions=[{'unit': 'a.timer'}])])

    def test_relative_identity_and_parent_traversal_fail(self):
        for key in ['relative', '/protected/../identity']:
            with self.assertRaises(ValueError):contract.validate_targets([self.target(identity_file=key)])

    def test_credentials_are_metadata_only(self):
        good = SimpleNamespace(st_mode=stat.S_IFREG | 0o600, st_uid=0)
        with patch.object(Path, 'lstat', return_value=good), patch.object(Path, 'read_bytes', side_effect=AssertionError('Secret read forbidden')):
            contract.validate_targets([REMOTE], verify_files=True)

    def test_unsafe_credentials_fail(self):
        for mode, owner in [(stat.S_IFLNK | 0o600, 0), (stat.S_IFREG | 0o644, 0), (stat.S_IFREG | 0o600, 1000)]:
            with patch.object(Path, 'lstat', return_value=SimpleNamespace(st_mode=mode, st_uid=owner)):
                with self.assertRaises(ValueError):contract.protected_file('/protected/identity', private=True)

    def test_ssh_has_no_ambient_agent_or_host_key_fallback(self):
        args = contract.ssh_options(REMOTE)
        for option in ['IdentitiesOnly=yes', 'IdentityAgent=none', 'StrictHostKeyChecking=yes',
                       'GlobalKnownHostsFile=/dev/null', 'UpdateHostKeys=no', 'VerifyHostKeyDNS=no']:
            self.assertIn(option, args)
        self.assertEqual(args[1:3], ['-F', '/dev/null'])
        self.assertEqual(args[args.index('-i') + 1], REMOTE['identity_file'])

class Observation(unittest.TestCase):
    def row(self, issues=None):
        return {'available': True, 'state': 'attention' if issues else 'healthy', 'issues': issues or []}

    def test_security_review_stays_visible_separate_from_workflow(self):
        value = observer.summarize([self.row([{'kind': 'security_finding'}])], {}, 1000000)
        self.assertEqual(value['state'], 'attention')
        self.assertEqual(value['workflow_state'], 'healthy')
        self.assertEqual(value['security_finding_count'], 1)
        self.assertEqual(value['observation_target_seconds'], 604800)
        self.assertFalse(value['observation_window_met'])

    def test_fresh_install_cannot_inherit_healthy_history(self):
        value = observer.summarize([self.row()], {}, 1000000)
        self.assertEqual(value['healthy_observation_seconds'], 0)

    def test_real_continuity_can_reach_exact_existing_target(self):
        value = observer.summarize([self.row()], {'observed_at': 1000000, 'healthy_since': 395500, 'workflow_state': 'healthy'}, 1000300)
        self.assertEqual(value['healthy_observation_seconds'], 604800)
        self.assertTrue(value['observation_window_met'])

    def test_gap_and_real_failure_reset_continuity(self):
        old = {'observed_at': 1000000, 'healthy_since': 395500, 'workflow_state': 'healthy'}
        self.assertEqual(observer.summarize([self.row()], old, 1000901)['healthy_observation_seconds'], 0)
        value = observer.summarize([self.row([{'kind': 'workflow_failure'}])], old, 1000300)
        self.assertIsNone(value['healthy_since'])
        self.assertFalse(value['observation_window_met'])

    def test_invalid_history_cannot_manufacture_acceptance(self):
        for started in [0, True, float('nan'), float('inf'), 1000001, '1']:
            with self.subTest(started=started):
                old = {'observed_at': 1000000, 'healthy_since': started, 'workflow_state': 'healthy'}
                self.assertEqual(observer.summarize([self.row()], old, 1000300)['healthy_observation_seconds'], 0)
        self.assertEqual(observer.summarize([self.row()], [], 1000300)['healthy_observation_seconds'], 0)

    def response(self, **fields):
        value = {'available': True, 'state': 'healthy', 'issues': [], 'observed_at': 1000000}
        value.update(fields)
        return SimpleNamespace(returncode=0, stdout=json.dumps(value))

    def test_nonfinite_or_boolean_probe_clocks_fail_closed(self):
        for stamp in [True, float('nan'), float('inf'), 999000]:
            with patch.object(observer.time, 'time', return_value=1000000), patch.object(observer.subprocess, 'run', return_value=self.response(observed_at=stamp)):
                self.assertFalse(observer.collect(REMOTE, '')['available'])

    def test_remote_cannot_replace_inventory_name(self):
        with patch.object(observer.time, 'time', return_value=1000000), patch.object(observer.subprocess, 'run', return_value=self.response(name='wrong')):
            self.assertEqual(observer.collect(REMOTE, '')['name'], 'REMOTE')

    def test_forced_command_remains_fixed(self):
        with patch.object(observer.time, 'time', return_value=1000000), patch.object(observer.subprocess, 'run', return_value=self.response()) as run:
            observer.collect({**REMOTE, 'forced_probe': True}, 'arbitrary source is not sent')
        self.assertEqual(run.call_args.args[0][-1], 'autonomy-probe')
        self.assertNotIn('arbitrary source is not sent', run.call_args.args[0])

    def test_prefix_locations_are_all_install_relative(self):
        self.assertEqual(observer.ROOT, observer.PREFIX / 'opt/daemon/state/phoenix')
        self.assertEqual(observer.CONFIG, observer.PREFIX / 'etc/daemon/autonomy-targets.json')
        self.assertEqual(observer.PROBE, observer.PREFIX / 'usr/local/lib/daemon/automation_probe.py')
        self.assertEqual(observer.PRIVATE, observer.PREFIX / 'var/lib/daemon/autonomy')

class DurableState(unittest.TestCase):
    def test_symlink_destination_preserves_victim(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp);victim = root/'victim';victim.write_text('unchanged');link = root/'state';link.symlink_to(victim)
            with self.assertRaises(ValueError):observer.atomic_json(link, {'x': 1}, 0o600)
            self.assertEqual(victim.read_text(), 'unchanged')

    def test_durable_private_state_replaces_with_expected_mode(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/'state';observer.atomic_json(path, {'x': 1}, 0o600)
            self.assertEqual(json.loads(path.read_text()), {'x': 1})
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(len(list(path.parent.iterdir())), 1)

    def test_failed_file_sync_retains_previous_state(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/'state';path.write_text('{"old":true}')
            with patch.object(observer.os, 'fsync', side_effect=OSError('synthetic failure')):
                with self.assertRaises(OSError):observer.atomic_json(path, {'new': True}, 0o600)
            self.assertEqual(json.loads(path.read_text()), {'old': True})
            self.assertEqual(len(list(path.parent.iterdir())), 1)

class Installation(unittest.TestCase):
    def test_actual_runtime_sources_match_manifest(self):
        self.assertEqual(set(install.bundle()), set(install.DESTINATIONS))

    def test_nonroot_fresh_install_stops_before_writing(self):
        with patch.object(install.os, 'geteuid', return_value=1000), patch.object(Path, 'mkdir', side_effect=AssertionError('Unexpected write')):
            with self.assertRaises(PermissionError):install.install('/new-prefix', '/missing-settings')

    def test_unit_limits_and_schedule_are_preserved(self):
        sources = install.bundle()
        for text in ['NoNewPrivileges=yes', 'ProtectSystem=strict', 'MemoryMax=256M', 'TimeoutStartSec=240']:
            self.assertIn(text, sources['service'])
        self.assertIn('OnUnitInactiveSec=300', sources['timer'])
        self.assertIn('RandomizedDelaySec=15', sources['timer'])

class FixedReceiver(unittest.TestCase):
    def test_other_ssh_commands_are_denied_before_profile_read(self):
        import runpy
        with patch.dict('os.environ', {'SSH_ORIGINAL_COMMAND': 'anything-else'}), patch.object(Path, 'read_text', side_effect=AssertionError('Unexpected profile read')):
            with self.assertRaises(SystemExit) as result:
                runpy.run_path(str(BASE/'fixed_receiver.py'), run_name='receiver_denied')
        self.assertEqual(result.exception.code, 126)

    def test_exact_command_runs_only_the_fixed_probe_and_profile(self):
        import runpy
        with patch.object(sys, 'stdin', io.StringIO()), patch.dict('os.environ', {'SSH_ORIGINAL_COMMAND': 'autonomy-probe'}), patch.object(Path, 'read_text', return_value='{"timers":[],"services":[]}') as read, patch.object(runpy, 'run_path') as run:
            code = (BASE/'fixed_receiver.py').read_bytes()
            exec(compile(code, str(BASE/'fixed_receiver.py'), 'exec'), {'__name__': 'receiver_test'})
        self.assertEqual(read.call_count, 1)
        run.assert_called_once_with('/usr/local/lib/daemon/automation_probe.py', run_name='__main__')

if __name__ == '__main__':
    unittest.main()
