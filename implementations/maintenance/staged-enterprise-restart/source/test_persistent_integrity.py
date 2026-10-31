import unittest
import automation_probe as p
class Tests(unittest.TestCase):
 def value(self):return {'available':True,'status':'review_required','entries':20,'baseline_changed':False,'validation':{'available':True,'metadata':{k:0 for k in ['metadata_unavailable','world_writable_regular_files','unowned_privileged_regular_files','unowned_capability_files','unexpected_missing_paths']},'checks':[{'state':'pass'}]}}
 def test_receipt_survives_loss_of_failed_unit_history(self):
  findings=p.merge_integrity_findings([],self.value());self.assertEqual(len(findings),1);self.assertEqual(findings[0]['kind'],'security_finding');self.assertEqual(findings[0]['unit'],'daemon-aide-check.service')
 def test_native_failed_unit_and_receipt_are_not_double_counted(self):
  original={'unit':'daemon-aide-check.service','kind':'security_finding','exit_status':'1'};self.assertEqual(p.merge_integrity_findings([original],self.value()),[original])
 def test_missing_validation_retains_review_and_workflow_attention(self):
  value=self.value();value['validation']={'available':False};findings=p.merge_integrity_findings([],value);self.assertEqual({x['kind'] for x in findings},{'security_finding','integrity_evidence'})
 def test_expired_or_invalid_receipt_is_not_current_evidence(self):
  value=self.value();value['available']=False;self.assertEqual(p.native_integrity_findings(value),[])
 def test_no_differences_is_not_reported_as_finding(self):
  value=self.value();value.update(status='no_differences',entries=0);self.assertEqual(p.native_integrity_findings(value),[])
 def test_metadata_risk_remains_separate(self):
  value=self.value();value['validation']['metadata']['world_writable_regular_files']=1;self.assertEqual(len(p.native_integrity_findings(value)),2)
 def test_boolean_count_does_not_create_retained_finding(self):
  value=self.value();value['entries']=True;self.assertEqual(p.native_integrity_findings(value),[])
if __name__=='__main__':unittest.main()
