import os
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import patch
from guard_grub_permissions import protect

class GuardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'grub.cfg'
        self.path.write_text('synthetic boot configuration\n')
        self.path.chmod(0o644)
        self.real_stat = os.fstat

    def owner(self, uid):
        def read(fd):
            s = self.real_stat(fd)
            return types.SimpleNamespace(st_uid=uid, st_gid=0, st_mode=s.st_mode,
                st_ino=s.st_ino, st_size=s.st_size, st_mtime_ns=s.st_mtime_ns)
        return read

    def test_changes_mode_only_and_is_idempotent(self):
        before = self.path.read_bytes()
        with patch('os.fstat', side_effect=self.owner(0)):
            self.assertTrue(protect(self.path)['changed'])
            self.assertFalse(protect(self.path)['changed'])
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)

    def test_rejects_wrong_owner(self):
        with patch('os.fstat', side_effect=self.owner(1000)):
            with self.assertRaises(RuntimeError): protect(self.path)
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o644)

    def test_rejects_symlink(self):
        link = self.path.with_name('link'); link.symlink_to(self.path)
        with self.assertRaises(OSError): protect(link)
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o644)

    def test_rejects_directory(self):
        with patch('os.fstat', side_effect=self.owner(0)):
            with self.assertRaises(RuntimeError): protect(self.path.parent)

if __name__ == '__main__': unittest.main()
