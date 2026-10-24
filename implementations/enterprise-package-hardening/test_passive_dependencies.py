import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import telnet_dependency_preflight as preflight


class PassiveReferences(unittest.TestCase):
    def test_review_requires_exact_path_and_hash(self):
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / 'inventory'
            content = 'Package: client\nDescription: uses telnet data\n'
            file.write_text(content)
            file.chmod(0o600)
            reviewed = {str(file): {'sha256': hashlib.sha256(content.encode()).hexdigest(),
                                   'reason': 'Reviewed fixture', 'non_executable': True}}
            with patch.object(preflight, 'REVIEWED_PASSIVE', reviewed):
                self.assertEqual(preflight.passive_reference(file, content), 'Reviewed fixture')
                self.assertIsNone(preflight.passive_reference(file, content + '\ntelnet host\n'))
                self.assertIsNone(preflight.passive_reference(file.with_name('different'), content))
                file.chmod(0o700)
                self.assertIsNone(preflight.passive_reference(file, content))

    def test_changed_description_with_command_cannot_inherit_review(self):
        file = Path('/opt/daemon/phoenix-tools/core.py')
        altered = 'PROFILES={"x":{"description":"telnet"}}\nimport subprocess\nsubprocess.run(["telnet","host"])\n'
        self.assertIsNone(preflight.passive_reference(file, altered))


if __name__ == '__main__':
    unittest.main()
