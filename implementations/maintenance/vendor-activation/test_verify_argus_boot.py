import unittest
import verify_argus_boot as v


def good():
    return dict(boot_changed=True, expected_kernel_active=True, expected_so_active=True,
                resume_marker_absent=True, reboot_advisory_exit=0, native_ready=True,
                failed_units_count=0, mounts_readwrite=True, cluster_green=True,
                zero_unassigned=True, index_query_complete=True,
                postboot_records=100, postboot_zeek_records=50, postboot_suricata_records=3)


class Acceptance(unittest.TestCase):
    def test_accepted_native_snapshot(self): self.assertTrue(v.accepted(good()))

    def test_each_gate_rejects(self):
        for k, x in good().items():
            with self.subTest(gate=k):
                r = good(); r[k] = False if x is True else (1 if x == 0 else 0)
                self.assertFalse(v.accepted(r))

    def test_boolean_cannot_be_record_count(self):
        r = good(); r['postboot_records'] = True; self.assertFalse(v.accepted(r))

    def test_missing_record_count_rejected(self):
        r = good(); r['postboot_records'] = None; self.assertFalse(v.accepted(r))
