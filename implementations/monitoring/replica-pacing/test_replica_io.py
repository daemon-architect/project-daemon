import hashlib
import io
import pathlib
import tempfile
import unittest
from unittest.mock import patch
import daemon_replica_io as pacing

class PacingTests(unittest.TestCase):
    def test_preserves_all_bytes_and_rate(self):
        now = [0.0]
        def sleep(n): now[0] += n
        payload = b'abcd' * 700000
        result = b''.join(pacing.blocks(io.BytesIO(payload), 1048576,
                                       lambda: now[0], sleep))
        self.assertEqual(result, payload)
        self.assertAlmostEqual(now[0], len(payload) / 1048576)

    def test_slow_read_does_not_bank_burst_credit(self):
        now = [0.0]; waits = []
        class Reader:
            count = 0
            def read(self, size):
                self.count += 1
                if self.count == 1: now[0] += 5; return b'ab'
                if self.count == 2: return b'cd'
                return b''
        def sleep(n): waits.append(n); now[0] += n
        self.assertEqual(b''.join(pacing.blocks(Reader(), 2, lambda: now[0], sleep)), b'abcd')
        self.assertEqual(waits, [0, 1])

    def test_invalid_rate_rejected(self):
        for rate in (0, -1, 2.5):
            with self.assertRaises(ValueError): list(pacing.blocks(io.BytesIO(b'x'), rate))

    def test_checksum_is_whole_file(self):
        with tempfile.TemporaryDirectory() as directory:
            p = pathlib.Path(directory) / 'sample'; p.write_bytes(b'original')
            with patch.object(pacing, 'blocks', side_effect=lambda reader, rate: iter([reader.read()])):
                a = pacing.digest(p, 1); p.write_bytes(b'changed'); b = pacing.digest(p, 1)
            self.assertEqual(a, hashlib.sha256(b'original').hexdigest())
            self.assertNotEqual(a, b)

if __name__ == '__main__': unittest.main()
