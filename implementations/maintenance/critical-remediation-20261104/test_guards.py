import unittest
from guarded_update import validate_apt_plan, validate_dnf_plan

class TransactionBoundaryTests(unittest.TestCase):
    def test_apt_refuses_any_removal(self):
        with self.assertRaises(AssertionError):validate_apt_plan('Inst apt (3.0.4)\nRemv openssh-server [10.0]', ['apt'])
    def test_apt_refuses_extra_component(self):
        with self.assertRaises(AssertionError):validate_apt_plan('Inst apt (3.0.4)\nInst libc6 (2.41)', ['apt'])
    def test_apt_accepts_only_reviewed_names(self):
        validate_apt_plan('Inst apt [3.0.3] (3.0.4)\nConf apt (3.0.4)', ['apt'])
    def test_dnf_refuses_foreign_source(self):
        with self.assertRaises(AssertionError):validate_dnf_plan([{'name':'kernel-core','repo':'unreviewed'}],[],'fixed.x86_64')
    def test_dnf_refuses_removal_of_unrelated_component(self):
        with self.assertRaises(AssertionError):validate_dnf_plan([], [{'name':'openssh-server','version':'10','arch':'x86_64'}],'fixed.x86_64')
    def test_dnf_refuses_running_boot_kernel_removal(self):
        with self.assertRaises(AssertionError):validate_dnf_plan([{'name':'kernel-core','repo':'baseos'}],[{'name':'kernel-core','version':'running','arch':'x86_64'}],'running.x86_64')
    def test_kernel_tools_do_not_count_as_boot_kernel(self):
        validate_dnf_plan([{'name':'kernel-tools','repo':'baseos'}],[{'name':'kernel-tools','version':'running','arch':'x86_64'}],'running.x86_64')
    def test_inactive_boot_kernel_can_be_retired(self):
        validate_dnf_plan([{'name':'kernel-core','repo':'baseos'}],[{'name':'kernel-core','version':'old','arch':'x86_64'}],'running.x86_64')
if __name__=='__main__':unittest.main()
