import unittest
from kernel_applicability import classify
class KernelContext(unittest.TestCase):
 def test_retained_and_active_do_not_disappear(self):
  f=[{'PkgName':'kernel-core','InstalledVersion':x} for x in ['6.12.0-211.62.1.el10_2','6.12.0-211.66.1.el10_2','0:6.12.0-211.66.1.el10_2.x86_64']]
  self.assertEqual(classify(f,'6.12.0-211.66.1.el10_2.x86_64'),{'running_kernel_matches':2,'other_installed_kernel_matches':1,'unresolved_kernel_matches':0})
 def test_userspace_kernel_tools_not_misclassified(self):
  self.assertEqual(sum(classify([{'PkgName':'kernel-tools','InstalledVersion':'6.12.0-1.el10'}],'6.12.0-2.el10.x86_64').values()),0)
 def test_unknown_format_not_called_inactive(self):
  self.assertEqual(classify([{'PkgName':'kernel-core','InstalledVersion':'unknown'}],'6.12.0-1.el10.x86_64')['unresolved_kernel_matches'],1)
 def test_uek_modules(self):
  f=[{'PkgName':'kernel-uek-modules-wireless','InstalledVersion':'6.12.0-1.el9uek'}]
  self.assertEqual(classify(f,'6.12.0-2.el9uek.x86_64')['other_installed_kernel_matches'],1)
 def test_prefix_collision(self):
  self.assertEqual(classify([{'PkgName':'kernel-core','InstalledVersion':'6.12.0-211.6.el10'}],'6.12.0-211.6.el10_2.x86_64')['running_kernel_matches'],0)
if __name__=='__main__':unittest.main()
