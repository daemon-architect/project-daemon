import unittest
from core_activation_probe import kernel_release,evaluate_kernel
class KernelTests(unittest.TestCase):
    def test_real_kernel_packages_and_meta_packages_are_distinct(self):
        self.assertEqual(kernel_release('linux-image-6.12.73+deb13-amd64'),'6.12.73+deb13-amd64')
        self.assertEqual(kernel_release('proxmox-kernel-6.17.2-1-pve-signed'),'6.17.2-1-pve')
        for n in ['linux-image-amd64','proxmox-kernel-6.17','linux-image-6.12.73-amd64-dbg','unrelated']:self.assertIsNone(kernel_release(n))
    def check(self,rows,running,marker=False,present=lambda r:True):
        return evaluate_kernel(rows,running,present,lambda a,b:(a>b)-(a<b),marker)
    def test_absent_marker_with_verified_current_kernel_is_known_false(self):
        d=self.check([('linux-image-6.12.1-amd64','2','installed')],'6.12.1-amd64')
        self.assertTrue(d['available']);self.assertFalse(d['required'])
    def test_new_installed_kernel_requires_activation(self):
        d=self.check([('linux-image-6.12.1-amd64','1','installed'),('linux-image-6.12.2-amd64','2','installed')],'6.12.1-amd64')
        self.assertTrue(d['required'])
    def test_marker_is_not_ignored_when_kernel_matches(self):
        self.assertTrue(self.check([('linux-image-6.12.1-amd64','1','installed')],'6.12.1-amd64',True)['required'])
    def test_missing_image_does_not_recommend_an_unproven_boot(self):
        d=self.check([('linux-image-6.12.1-amd64','1','installed')],'6.12.1-amd64',present=lambda r:False)
        self.assertFalse(d['available']);self.assertIsNone(d['required'])
    def test_no_catalog_is_unknown(self):
        d=self.check([],'unknown');self.assertFalse(d['available']);self.assertIsNone(d['required'])
    def test_equal_version_flavors_do_not_force_a_reboot(self):
        d=self.check([('linux-image-6.12.1-amd64','1','installed'),('linux-image-6.12.1-rt-amd64','1','installed')],'6.12.1-amd64')
        self.assertFalse(d['required'])
    def test_removed_packages_are_not_installed_candidates(self):
        d=self.check([('linux-image-6.12.1-amd64','1','installed'),('linux-image-6.12.2-amd64','2','config-files')],'6.12.1-amd64')
        self.assertFalse(d['required'])
if __name__=='__main__':unittest.main()
