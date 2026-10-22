import pathlib,tempfile,unittest
from core_reboot_evidence import collect, targets

class CoreEvidenceTests(unittest.TestCase):
 def test_allowlist(self):
  self.assertEqual(targets("TARGETS=[('ctrl',None)]"),[('ctrl',None)])
 def test_never_executes(self):
  with self.assertRaises(ValueError): targets("TARGETS=__import__('os').system('false')")
 def test_duplicates(self):
  with self.assertRaises(ValueError): targets("TARGETS=[('ctrl',None),('ctrl',None)]")
 def test_missing_is_not_clean(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'cycle';p.write_text("TARGETS=[('ctrl',None),('mon','example.invalid')]")
   def remote(address,code,timeout):
    if address: raise RuntimeError('must not expose details')
    return {'observed_at':1,'running_kernel':'example','marker_present':False,'required':None,'available':False}
   result=collect(remote,str(p))
   self.assertIsNone(result['members'][0]['required'])
   self.assertFalse(result['members'][1]['available'])
   self.assertNotIn('must not expose',str(result))
 def test_activation_limits_visible(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'cycle';p.write_text("TARGETS=[('ctrl',None)]")
   result=collect(lambda *a:dict(observed_at=1,running_kernel='example',marker_present=False,required=None,available=False,activation_checks={'processes_using_deleted_system_code':2,'unreadable_processes':1,'kernel_symlink_matches_running':None}),str(p))
   text=result['receipts']['Current activation: CTRL']['state']
   self.assertIn('deleted system-code processes: 2',text)
   self.assertIn('unreadable processes: 1',text)
   self.assertIn('kernel symlink: not available',text)
   self.assertIsNone(result['members'][0]['required'])
 def test_required(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'cycle';p.write_text("TARGETS=[('ctrl',None)]")
   result=collect(lambda *a:dict(observed_at=1,running_kernel='example',marker_present=True,required=True,available=True),str(p))
   self.assertTrue(result['members'][0]['required'])
if __name__=='__main__':unittest.main()
