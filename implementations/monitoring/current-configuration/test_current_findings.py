import ast,pathlib,unittest
HERE=pathlib.Path(__file__).parent;source=(HERE.parent/'publisher-provenance/source/automation_probe.py').read_text();ns={}
exec('\n'.join(ast.get_source_segment(source,n) for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name in ['native_integrity_findings','merge_integrity_findings']),ns)
class Finding(unittest.TestCase):
 def evidence(self):return {'available':True,'status':'review_required','entries':1,'baseline_changed':False,'validation':{'available':True,'metadata':{'metadata_unavailable':0,'world_writable_regular_files':0,'unowned_privileged_regular_files':0,'unowned_capability_files':0,'unexpected_missing_paths':0},'checks':[{'state':'pass'}]}}
 def test_pass_does_not_hide_original(self):
  e=self.evidence();e['validation']['configuration_validation']={'available':True,'state':'passed'};self.assertEqual(len(ns['native_integrity_findings'](e)),1)
 def test_configuration_failure_has_finding(self):
  e=self.evidence();e['validation']['configuration_validation']={'available':False,'state':'review_required'};self.assertEqual(len(ns['native_integrity_findings'](e)),2)
 def test_failure_visible_without_original_differences(self):
  e=self.evidence();e.update(entries=0,status='no_differences');e['validation']['configuration_validation']={'available':False,'state':'review_required'};r=ns['native_integrity_findings'](e);self.assertEqual(len(r),1);self.assertIn('configuration validation',r[0]['reason'])
if __name__=='__main__':unittest.main()
