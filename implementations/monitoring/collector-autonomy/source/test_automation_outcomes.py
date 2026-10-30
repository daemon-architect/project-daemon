import unittest
from automation_outcomes import classify

def host(issues=None,state=None):
    issues=[] if issues is None else issues
    return {'available':True,'state':state or ('attention' if issues else 'healthy'),'issues':issues}
class OutcomeTests(unittest.TestCase):
    def test_normal_execution_is_healthy(self):self.assertTrue(classify([host()])['workflow_healthy'])
    def test_findings_stay_counted_without_becoming_execution_failure(self):
        value=classify([host([{'kind':'security_finding'}])])
        self.assertTrue(value['workflow_healthy']);self.assertEqual(value['security_finding_count'],1)
    def test_actual_job_failure_blocks_acceptance(self):
        value=classify([host([{'kind':'security_finding'},{'kind':'workflow_failure'}])])
        self.assertFalse(value['workflow_healthy']);self.assertEqual(value['workflow_issue_count'],1);self.assertEqual(value['security_finding_count'],1)
    def test_unavailable_host_blocks_acceptance(self):self.assertFalse(classify([{'available':False}])['workflow_healthy'])
    def test_missing_or_malformed_inventory_is_not_healthy(self):
        for rows in [[],None,[None],[{'available':True,'issues':None}]]:
            with self.subTest(rows=rows):self.assertFalse(classify(rows)['workflow_healthy'])
    def test_unknown_issue_types_are_fail_closed(self):self.assertFalse(classify([host([{'kind':'unknown'}])])['workflow_healthy'])
    def test_unexplained_attention_is_not_dismissed(self):self.assertFalse(classify([host([],state='attention')])['workflow_healthy'])
if __name__=='__main__':unittest.main()
