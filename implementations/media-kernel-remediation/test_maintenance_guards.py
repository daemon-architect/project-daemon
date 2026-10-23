import json
from pathlib import Path
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import media_quiesce
import remove_unused_telnet


class MaintenanceGuards(unittest.TestCase):
    def test_scheduling_scope_keeps_protection_running(self):
        scenarios = [
            ('daemon-import.timer', ['daemon-import.service'], True),
            ('daemon-egress-reconcile.timer', ['daemon-egress-reconcile.service'], False),
            ('daemon-proton-auto-update.timer', ['daemon-proton-auto-update.service'], False),
            ('daemon-security-verification.timer', ['daemon-security-verification.service'], False),
            ('other.timer', ['other.service'], False),
            ('daemon-import.service', ['daemon-import.service'], False),
            ('x;stop.timer', ['daemon-import.service'], False),
        ]
        for timer, triggers, permitted in scenarios:
            with self.subTest(timer=timer):
                self.assertEqual(media_quiesce.selected(timer, triggers), permitted)

    def test_bad_evidence_cannot_reach_package_operations(self):
        with tempfile.TemporaryDirectory() as root:
            evidence = Path(root) / 'preflight.json'
            evidence.write_text(json.dumps({}))
            scenarios = [(0o100644, time.time()), (0o100600, time.time() - 3600),
                         (0o100600, time.time() + 3600)]
            for mode, mtime in scenarios:
                with self.subTest(mode=mode, mtime=mtime):
                    metadata = SimpleNamespace(st_uid=0, st_mode=mode, st_mtime=mtime)
                    with patch.object(remove_unused_telnet.os, 'geteuid', return_value=0), \
                         patch.object(Path, 'stat', return_value=metadata), \
                         patch.object(remove_unused_telnet, 'run') as commands:
                        with self.assertRaises(AssertionError):
                            remove_unused_telnet.apply(evidence)
                        commands.assert_not_called()


if __name__ == '__main__':
    unittest.main()
