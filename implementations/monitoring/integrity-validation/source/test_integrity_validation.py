import stat,subprocess,unittest
import integrity_validation as m

def row(path='/etc/example',kind='rpm_content_difference',config=True,change='changed'):
    return {'path':path,'classification':kind,'config':config,'aide_change':change}
def good():return [{'id':k,'state':'pass','warning_count':0} for k in sorted(m.CHECK_IDS)]
def regular(p):return {'mode':stat.S_IFREG|0o644,'capabilities':False}
class ValidationTests(unittest.TestCase):
    def test_configuration_difference_is_not_accepted(self):
        d=m.enrich([row()],regular,good());self.assertEqual(d['categories']['package_configuration_differences'],1);self.assertEqual(d['state'],'review_required');self.assertFalse(d['baseline_changed'])
    def test_generated_paths_are_context_not_vendor_byte_matches(self):
        d=m.summarize([row('/usr/lib64/gconv/gconv-modules.cache',config=False),row('/etc/selinux/targeted/policy/policy.35',config=False)],regular)
        self.assertEqual(d['categories']['package_matches'],0);self.assertEqual(d['categories']['generated_conversion_cache_differences'],1);self.assertEqual(d['categories']['generated_policy_differences'],1)
    def test_unknown_differences_remain_counted(self):
        d=m.summarize([row('/usr/bin/unexpected',config=False)],regular);self.assertEqual(d['categories']['other_package_differences'],1)
    def test_symlink_permissions_are_not_world_writable_file_findings(self):
        d=m.summarize([row(kind='unowned_or_multiple_owners')],lambda p:{'mode':stat.S_IFLNK|0o777,'capabilities':False});self.assertEqual(d['metadata']['world_writable_regular_files'],0)
    def test_unowned_privilege_and_writable_files_remain_risks(self):
        d=m.summarize([row(kind='unowned_or_multiple_owners')],lambda p:{'mode':stat.S_IFREG|0o4777,'capabilities':True});self.assertEqual(d['metadata']['world_writable_regular_files'],1);self.assertEqual(d['metadata']['unowned_privileged_regular_files'],1);self.assertEqual(d['metadata']['unowned_capability_files'],1)
    def test_removed_path_is_never_a_deletion_action(self):
        def missing(p):raise FileNotFoundError()
        d=m.summarize([row(kind='unowned_or_multiple_owners',change='removed')],missing);self.assertEqual(d['categories']['unowned_missing'],1);self.assertEqual(d['metadata']['unexpected_missing_paths'],0)
    def test_newly_missing_path_is_not_silently_dismissed(self):
        def missing(p):raise FileNotFoundError()
        self.assertEqual(m.summarize([row()],missing)['metadata']['unexpected_missing_paths'],1)
    def test_malformed_inputs_fail_closed(self):
        for rows in [None,[None],[row(path='relative')],[row(kind='unknown')]]:
            with self.subTest(rows=rows),self.assertRaises(ValueError):m.summarize(rows,regular)
    def test_missing_home_warning_is_visible_and_not_a_pass(self):
        self.assertEqual(m.classify_account_check(2,"user 'service': directory '/missing' does not exist\npwck: no changes\n"),('warning',1))
    def test_other_account_failure_is_not_whitelisted(self):self.assertEqual(m.classify_account_check(2,'invalid entry'),('fail',1))
    def test_check_inventory_cannot_silently_shrink(self):
        with self.assertRaises(ValueError):m.enrich([],regular,good()[:-1])
    def test_missing_tool_and_timeout_are_explicit(self):
        d=m.native_checks(which=lambda n:None);self.assertEqual(next(r for r in d if r['id']=='nginx')['state'],'not_applicable');self.assertEqual(next(r for r in d if r['id']=='selinux')['state'],'unavailable')
        def timeout(args):raise subprocess.TimeoutExpired(args,15)
        self.assertTrue(all(r['state']=='unavailable' for r in m.native_checks(timeout,lambda n:'/tool') if r['id']!='nginx'))
    def test_output_has_no_source_paths_or_account_output(self):
        d=m.enrich([row('/etc/private-example')],regular,good());self.assertNotIn('/etc/private-example',str(d));self.assertNotIn('path',d)
    def test_uid_zero_and_duplicate_uids_cannot_be_dismissed_as_home_warnings(self):
        self.assertEqual(m.account_structure('root:x:0:0:root:/root:/bin/sh'),0)
        self.assertGreater(m.account_structure('root:x:0:0:root:/root:/bin/sh\nextra:x:0:0:extra:/root:/bin/sh'),0)
        self.assertGreater(m.account_structure('broken'),0)
    def test_permission_denial_is_not_claimed_as_a_missing_file(self):
        def denied(p):raise PermissionError()
        d=m.summarize([row(kind='unowned_or_multiple_owners')],denied)
        self.assertEqual(d['metadata']['metadata_unavailable'],1);self.assertEqual(d['categories']['unowned_missing'],0)
if __name__=='__main__':unittest.main()
