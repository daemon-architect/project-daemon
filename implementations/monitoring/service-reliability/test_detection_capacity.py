"""High-volume coverage and resource-bound regression tests; synthetic events only."""
import importlib.util
from pathlib import Path
import unittest
import tempfile
import contextlib
import io
import json
from unittest.mock import patch
import argus_paging

spec = importlib.util.spec_from_file_location('capacity_normalizer', Path(__file__).with_name('argus-normalizer.py'))
worker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(worker)

class Capacity(unittest.TestCase):
    def reader(self, total):
        calls = []
        def request(path, method, body):
            calls.append((path, method, body))
            if '/_pit?' in path:
                return {'id': 'synthetic-context', '_shards': {'failed': 0}}
            if method == 'DELETE':
                return {'succeeded': True}
            before = body.get('search_after', [None, total + 1])[1]
            ids = range(before - 1, max(0, before - 1 - body['size']), -1)
            hits = [{'_id': str(n), 'sort': ['synthetic-timestamp', n]} for n in ids]
            return {'hits': {'total': {'value': total, 'relation': 'eq'}, 'hits': hits}}
        return calls, request

    def test_previous_limit_cannot_cover_burst(self):
        calls, request = self.reader(12765)
        hits, result = argus_paging.recent_hits('synthetic-detections', request, page_size=100)
        self.assertEqual(len(hits), 2000)
        self.assertFalse(result['complete'])
        self.assertEqual(result['pages'], 20)
        self.assertEqual(calls[-1][1], 'DELETE')

    def test_actual_worker_capacity_covers_burst(self):
        calls, request = self.reader(12765)
        with patch.object(worker, 'request', request), patch.object(worker, 'QUERY_STATS', {}):
            hits = worker.query('synthetic-detections')
            result = worker.QUERY_STATS['synthetic-detections']
        self.assertEqual([h['_id'] for h in hits], [str(i) for i in range(1, 12766)])
        self.assertTrue(result['complete'])
        self.assertEqual(result['pages'], 13)
        self.assertEqual(calls[-1][1], 'DELETE')

    def test_larger_burst_still_reports_incomplete(self):
        calls, request = self.reader(20001)
        hits, result = argus_paging.recent_hits('synthetic-detections', request, page_size=worker.QUERY_SIZE)
        self.assertEqual(len(hits), 20000)
        self.assertFalse(result['complete'])
        self.assertEqual(result['page_limit'], 20)
        self.assertEqual(calls[-1][1], 'DELETE')

    def test_time_bound_still_closes_context(self):
        calls, request = self.reader(12765)
        with patch.object(argus_paging.time, 'monotonic', side_effect=[0, 0, 21]):
            hits, result = argus_paging.recent_hits('synthetic-detections', request, page_size=worker.QUERY_SIZE)
        self.assertEqual(len(hits), 1000)
        self.assertFalse(result['complete'])
        self.assertEqual(calls[-1][1], 'DELETE')

class DedupCapacity(unittest.TestCase):
    def test_repeated_large_window_does_not_reemit(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            replacements = {
                'STATE_DIR': root / 'state', 'OUT_DIR': root / 'events',
                'CURSOR': root / 'state/cursor.json', 'CURRENT': root / 'state/current.json',
                'EVENTS': root / 'events/feed.jsonl', 'ASSET_FILE': root / 'assets.json',
                'QUERY_STATS': {},
            }
            with contextlib.ExitStack() as stack:
                for name, value in replacements.items():
                    stack.enter_context(patch.object(worker, name, value))
                def query(index):
                    count = 12765 if index == worker.STREAMS[0] else 0
                    worker.QUERY_STATS[index] = {'complete': True, 'returned': count, 'total': count}
                    return [{'_index': 'synthetic-index', '_id': str(n), '_source': {}}
                            for n in range(count)]
                stack.enter_context(patch.object(worker, 'query', side_effect=query))
                stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
                worker.main()
                worker.main()
                state = json.loads(worker.CURSOR.read_text())
                self.assertEqual(state['seen_count'], 12765)
                self.assertEqual(state['emitted_this_run'], 0)
                self.assertEqual(len(worker.EVENTS.read_text().splitlines()), 12765)

if __name__ == '__main__':
    unittest.main()
