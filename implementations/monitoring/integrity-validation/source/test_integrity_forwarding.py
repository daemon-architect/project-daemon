import copy,unittest
from automation_probe import native_integrity_evidence,native_integrity_findings,complete_nginx_validation
from integrity_validation import CATEGORIES,METADATA,CHECK_IDS

def evidence():return {'schema_version':1,'baseline_changed':False,'state':'review_required','observed_at':1000,'entries':0,'categories':{k:0 for k in CATEGORIES},'metadata':{k:0 for k in METADATA},'checks':[{'id':k,'state':'pass','warning_count':0} for k in sorted(CHECK_IDS)]}
class ForwardingTests(unittest.TestCase):
    def check(self,d):return native_integrity_evidence(d,1000,900,1100)
    def test_complete_current_receipt_is_forwarded(self):self.assertTrue(self.check(evidence())['available'])
    def test_arbitrary_fields_never_leave_host(self):
        d=evidence();d['raw_output']='PRIVATE';d['checks'][0]['raw_output']='PRIVATE';self.assertNotIn('PRIVATE',str(self.check(d)))
    def test_baseline_change_cannot_be_presented_as_this_validation(self):
        d=evidence();d['baseline_changed']=True;self.assertFalse(self.check(d)['available'])
    def test_future_and_mismatched_timestamps_are_unavailable(self):
        for stamp in [1200,800,float('nan')]:
            d=evidence();d['observed_at']=stamp;self.assertFalse(self.check(d)['available'])
    def test_counts_must_be_exact_bounded_integers(self):
        for n in [True,-1,20001,'0']:
            d=evidence();d['categories']['package_matches']=n;self.assertFalse(self.check(d)['available'])
    def test_omitted_native_check_fails_closed(self):
        d=evidence();d['checks'].pop();self.assertFalse(self.check(d)['available'])
    def test_failed_native_result_stays_visible(self):
        d=evidence();d['checks'][0]['state']='fail';r=self.check(d);self.assertTrue(r['available']);self.assertEqual(r['checks'][0]['state'],'fail')
    def test_required_checks_cannot_be_skipped(self):
        d=evidence();next(x for x in d['checks'] if x['id']=='selinux')['state']='not_applicable';self.assertFalse(self.check(d)['available'])
    def test_native_security_failure_is_a_finding_not_a_restart_instruction(self):
        v=self.check(evidence());v['checks'][0]['state']='fail';rows=native_integrity_findings({'available':True,'validation':v});self.assertEqual(rows[0]['kind'],'security_finding')
    def test_incomplete_metadata_is_not_healthy_execution_evidence(self):
        v=self.check(evidence());v['metadata']['metadata_unavailable']=1;self.assertEqual(native_integrity_findings({'available':True,'validation':v})[0]['kind'],'integrity_evidence')
    def test_passed_native_checks_do_not_erase_baseline_findings(self):
        v=self.check(evidence());self.assertEqual(native_integrity_findings({'available':True,'validation':v}),[]);self.assertFalse(v['baseline_changed'])
    def test_nginx_runs_only_the_fixed_command_outside_triage(self):
        d=evidence();next(x for x in d['checks'] if x['id']=='nginx')['state']='observer_required';v={'available':True,'validation':self.check(d)};calls=[]
        r=complete_nginx_validation(v,lambda a:calls.append(a) or 0);self.assertEqual(calls,[['/usr/sbin/nginx','-t']]);self.assertEqual(next(x for x in r['validation']['checks'] if x['id']=='nginx')['state'],'pass')
    def test_nginx_execution_failure_remains_visible(self):
        d=evidence();next(x for x in d['checks'] if x['id']=='nginx')['state']='observer_required';v={'available':True,'validation':self.check(d)}
        complete_nginx_validation(v,lambda a:None);self.assertEqual(native_integrity_findings(v)[0]['kind'],'security_finding')
if __name__=='__main__':unittest.main()
