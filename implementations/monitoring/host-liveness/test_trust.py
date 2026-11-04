import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import enforce_ansible_trust as t

class Trust(unittest.TestCase):
    def test_peer_identity_and_authorization_are_separate(self):
        self.assertEqual(t.peer_result(255,'Permission denied (publickey,keyboard-interactive).'),(True,False))
        self.assertEqual(t.peer_result(0,''),(True,True))
    def test_key_failures_are_never_trusted(self):
        for message in ['Host key verification failed','REMOTE HOST IDENTIFICATION HAS CHANGED','Load key: Permission denied','Connection timed out']:
            self.assertEqual(t.peer_result(255,message),(False,False))
    def test_rollback_does_not_erase_concurrent_pin_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'known';p.write_bytes(b'concurrent')
            with patch.object(t,'write') as write:
                with self.assertRaises(RuntimeError):t.rollback_alias(p,b'expected',b'before')
                write.assert_not_called()
    def test_verified_own_change_can_be_rolled_back(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'known';p.write_bytes(b'expected')
            with patch.object(t,'write') as write:t.rollback_alias(p,b'expected',b'before');write.assert_called_once_with(p,b'before',0o600)
