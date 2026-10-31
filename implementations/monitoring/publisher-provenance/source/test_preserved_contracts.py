"""Exercise the preserved integrity/transport contracts against the new probe."""
import importlib.util,pathlib,sys,unittest
import automation_probe

def load_tests(loader,tests,pattern):
 root=pathlib.Path(__file__).resolve().parents[2]/'integrity-validation'/'source'
 if not root.is_dir():raise RuntimeError('Existing integrity-validation source is required')
 sys.path.append(str(root))
 for name in ['test_integrity_forwarding','test_integrity_validation','test_probe_regressions']:
  spec=importlib.util.spec_from_file_location('preserved_'+name,root/(name+'.py'));module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);tests.addTests(loader.loadTestsFromModule(module))
 return tests
