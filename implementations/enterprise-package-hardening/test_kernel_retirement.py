import unittest
from retire_obsolete_kernel import validate_plan, expected_packages, package_maintenance_pending, CURRENT, FALLBACK


class KernelRetirementGuards(unittest.TestCase):
    def test_empty_and_unrelated_jobs_are_distinct_from_package_jobs(self):
        self.assertFalse(package_maintenance_pending(''))
        self.assertFalse(package_maintenance_pending('  12 status.service start running\n'))
        self.assertTrue(package_maintenance_pending('13 daemon-media-stable-update.service start running\n'))
        with self.assertRaises(AssertionError):
            package_maintenance_pending('unexpected output')
    def test_exact_reviewed_oldest_only(self):
        validate_plan(list(expected_packages()), [], CURRENT, '/boot/vmlinuz-' + CURRENT)

    def test_wrong_running_or_default_kernel_stops(self):
        for running, default in [(FALLBACK, '/boot/vmlinuz-' + CURRENT),
                                 (CURRENT, '/boot/vmlinuz-' + FALLBACK)]:
            with self.subTest(running=running, default=default), self.assertRaises(AssertionError):
                validate_plan(list(expected_packages()), [], running, default)

    def test_protected_or_extra_removal_and_install_stops(self):
        for remove, install in [(list(expected_packages()) + ['nginx-1'], []),
                                (list(expected_packages())[:-1], []),
                                (['kernel-core-' + CURRENT], []),
                                (['kernel-core-' + FALLBACK], []),
                                (list(expected_packages()), ['new-package'])]:
            with self.subTest(remove=remove, install=install), self.assertRaises(AssertionError):
                validate_plan(remove, install, CURRENT, '/boot/vmlinuz-' + CURRENT)


if __name__ == '__main__':
    unittest.main()
