import unittest
from register_controller_root import validate_change


class RootTrustGuards(unittest.TestCase):
    def test_only_verified_addition(self):
        validate_change({'a' * 64}, {'a' * 64, 'b' * 64}, 'b' * 64)

    def test_replacement_extra_missing_or_invalid_anchor_fails(self):
        for after, expected in [({'b' * 64}, 'b' * 64),
                                ({'a' * 64, 'b' * 64, 'c' * 64}, 'b' * 64),
                                ({'a' * 64}, 'b' * 64),
                                ({'a' * 64}, '*')]:
            with self.subTest(after=after), self.assertRaises(AssertionError):
                validate_change({'a' * 64}, after, expected)


if __name__ == '__main__':
    unittest.main()
