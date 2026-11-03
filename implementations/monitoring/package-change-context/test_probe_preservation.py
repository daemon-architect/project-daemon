import ast,hashlib,pathlib,unittest
HERE=pathlib.Path(__file__).parent
PROBE=HERE.parent/'publisher-provenance/source/automation_probe.py'
text=PROBE.read_text();tree=ast.parse(text);ns={}
exec('\n'.join(ast.get_source_segment(text,n) for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ['native_integrity_findings','merge_integrity_findings']),ns)
class Preservation(unittest.TestCase):
 def evidence(self):return {'available':True,'status':'review_required','entries':1,'baseline_changed':False,'validation':{'available':True,'metadata':{'metadata_unavailable':0,'world_writable_regular_files':0,'unowned_privileged_regular_files':0,'unowned_capability_files':0,'unexpected_missing_paths':0},'checks':[{'state':'pass'}]}}
 def test_dated_findings_retained_when_native_checks_pass(self):self.assertEqual(ns['native_integrity_findings'](self.evidence())[0]['unit'],'daemon-aide-check.service')
 def test_incomplete_validation_does_not_hide_original_finding(self):
  e=self.evidence();e['validation']={'available':False};r=ns['native_integrity_findings'](e);self.assertEqual([x['kind'] for x in r],['security_finding','integrity_evidence'])
 def test_merge_preserves_existing_without_duplicate_findings(self):
  e=self.evidence();r=ns['native_integrity_findings'](e);self.assertEqual(ns['merge_integrity_findings'](r,e),r)
 def test_metadata_risks_remain_additional_findings(self):
  e=self.evidence();e['validation']['metadata']['world_writable_regular_files']=1;self.assertEqual(len(ns['native_integrity_findings'](e)),2)
 def test_published_collector_exactly_matches_accepted_native_source(self):self.assertEqual(hashlib.sha256(PROBE.read_bytes()).hexdigest(),'0c2d7aa8ec24587fb2e1756b5ca1c06df744a00b4ca387a66a37595414112708')
if __name__=='__main__':unittest.main()
