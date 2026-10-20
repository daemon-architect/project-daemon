import unittest
from unittest.mock import patch
import cutover_nas as n
class Gates(unittest.TestCase):
    def test_activation_requires_frozen_state(self):
        with patch.object(n,'load',return_value={'state':'PREPARED_NOT_QUIESCED'}),patch.object(n,'call') as api:
            with self.assertRaises(AssertionError):n.stage('activate')
            api.assert_not_called()
    def test_no_rollback_after_writes_released(self):
        with patch.object(n,'load',return_value={'writes_released':True}),patch.object(n,'call') as api:
            with self.assertRaises(AssertionError):n.stage('rollback_before_release')
            api.assert_not_called()
    def test_release_requires_verified_updated_paths(self):
        with patch.object(n,'load',return_value={'state':'FROZEN'}),patch.object(n,'call') as api:
            with self.assertRaises(AssertionError):n.stage('release')
            api.assert_not_called()
if __name__=='__main__':unittest.main()
