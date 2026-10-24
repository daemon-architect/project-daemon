import time
import unittest
from unittest.mock import patch
import agent_guard
import aggregate
import delivery_query


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        self.now = 2000
        self.probe = {'probe_id': 'a' * 32, 'submitted': True,
                      'started_at': 1900, 'expected_hostname': 'host.example.invalid'}

    def test_rate_limit_and_clock_change(self):
        self.assertFalse(agent_guard.delivery_due(self.probe, self.now))
        self.assertTrue(agent_guard.delivery_due(self.probe, 2800))
        self.assertTrue(agent_guard.delivery_due(self.probe, 1800))
        self.assertTrue(agent_guard.delivery_due({}, self.now))

    def test_submission_is_only_fixed_local_logger(self):
        with patch.object(agent_guard, 'command') as cmd:
            cmd.return_value.returncode = 0
            result = agent_guard.submit_delivery_probe('mon', self.now)
        self.assertTrue(result['submitted'])
        args = cmd.call_args.args
        self.assertEqual(args[:7], ('logger', '-p', 'authpriv.notice', '-t', 'daemon-delivery-probe', '--', args[6]))
        self.assertTrue(args[-1].startswith('DAEMON_LOG_DELIVERY role=mon id='))
        with self.assertRaises(AssertionError):
            agent_guard.submit_delivery_probe('invalid', self.now)

    def test_validation_rejects_query_injection_and_stale_marker(self):
        delivery_query.validate({'host': self.probe}, self.now)
        for bad in [dict(self.probe, probe_id='*'), dict(self.probe, started_at=1),
                    dict(self.probe, expected_hostname='invalid; command')]:
            with self.assertRaises(ValueError):
                delivery_query.validate({'host': bad}, self.now)

    def data(self, hostname='host', **extra):
        return {'hits': {'total': {'value': 1}, 'hits': [{'_source': {
            'message': self.probe['probe_id'], 'host': {'name': hostname},
            'observer': {'name': 'host'}, 'event': {'dataset': 'system.auth'}}}]}, **extra}

    def test_identity_not_observer(self):
        for hostname, expected in [('HOST', 'verified'), ('different', 'identity-review')]:
            result = delivery_query.classify({'host': self.probe}, self.data(hostname))['host']
            self.assertEqual(result['state'], expected)
            self.assertNotIn('message', result)

    def test_partial_and_missing_never_pass(self):
        for data in [self.data(timed_out=True), self.data(_shards={'failed': 1}),
                     {'hits': {'total': 0, 'hits': []}}]:
            self.assertNotEqual(delivery_query.classify({'host': self.probe}, data)['host']['state'], 'verified')

    def row(self, **changes):
        return dict({'name': 'host', 'state': 'healthy', 'reason': 'Agent healthy',
                     'delivery_probe': self.probe}, **changes)

    def test_verified_cache_preserves_actual_time(self):
        row = self.row()
        prior = {'hosts': [{'name': 'host', 'delivery': {
            'probe_id': self.probe['probe_id'], 'state': 'verified', 'last_verified_at': 1950}}]}
        self.assertFalse(aggregate.prepare_delivery([row], prior, self.now))
        aggregate.finish_delivery([row], {})
        self.assertEqual(row['delivery']['last_verified_at'], 1950)
        self.assertTrue(row['delivery']['cached'])
        self.assertEqual(row['state'], 'healthy')

    def test_changed_marker_requires_new_evidence(self):
        row = self.row()
        prior = {'hosts': [{'name': 'host', 'delivery': {'state': 'verified',
                 'probe_id': 'b' * 32, 'last_verified_at': 1950}}]}
        self.assertIn('host', aggregate.prepare_delivery([row], prior, self.now))
        aggregate.finish_delivery([row], {})
        self.assertEqual(row['state'], 'review')
        self.assertEqual(row['delivery']['state'], 'pending')

    def test_stale_proof_and_failed_collection_not_healthy(self):
        row = self.row(delivery_probe=dict(self.probe, started_at=1))
        self.assertFalse(aggregate.prepare_delivery([row], {}, self.now))
        aggregate.finish_delivery([row], {})
        self.assertEqual(row['delivery']['state'], 'stale')
        self.assertEqual(row['state'], 'review')
        row = self.row(state='failed')
        aggregate.prepare_delivery([row], {}, self.now)
        aggregate.finish_delivery([row], {'checked_at': self.now, 'sources': {
            'host': {'state': 'verified'}}})
        self.assertEqual(row['state'], 'failed')

    def test_query_failure_not_verified(self):
        row = self.row()
        aggregate.prepare_delivery([row], {}, self.now)
        aggregate.finish_delivery([row], {'checked_at': self.now, 'sources': {
            'host': {'state': 'query-failed'}}})
        self.assertEqual(row['delivery']['state'], 'query-failed')
        self.assertEqual(row['state'], 'review')


if __name__ == '__main__':
    unittest.main()
