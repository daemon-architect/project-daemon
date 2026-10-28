import pathlib,tempfile,unittest
from unittest.mock import patch
import daemon_vendor_source as m
class VendorSource(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.b=pathlib.Path(self.tmp.name);self.local=self.b/'local';self.default=self.b/'default';self.local.mkdir();self.default.mkdir();self.p=patch.object(m,'SOURCE_ROOTS',(self.local,self.default));self.p.start()
 def tearDown(self):self.p.stop();self.tmp.cleanup()
 def write(self,path,text):path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text)
 def test_current_vendor_content_is_read_each_time(self):
  p=self.default/'example/init.sls';self.write(p,'# version one\n');self.assertEqual(m.render('',sls='example').read(),'# version one\n');self.write(p,'# version two\n');self.assertEqual(m.render('',sls='example').read(),'# version two\n')
 def test_existing_local_customization_precedes_default(self):
  self.write(self.default/'example.sls','# default\n');self.write(self.local/'example.sls','# local\n');self.assertEqual(m.render('',sls='example').read(),'# local\n')
 def test_nested_namespace(self):
  self.write(self.default/'nested/example.sls','# nested\n');self.assertEqual(m.render('',sls='nested.example').read(),'# nested\n')
 def test_missing_source_fails(self):
  with self.assertRaises(ValueError):m.render('',sls='missing')
 def test_traversal_and_other_environment_fail(self):
  for value in ['../secret','example/../../secret','example..other','']:
   with self.assertRaises(ValueError):m.render('',sls=value)
  with self.assertRaises(ValueError):m.render('',sls='example',saltenv='unreviewed')
 def test_escaping_symlink_fails(self):
  self.write(self.b/'outside.sls','# outside\n');(self.default/'example.sls').symlink_to(self.b/'outside.sls')
  with self.assertRaises(ValueError):m.render('',sls='example')
 def test_new_renderer_language_requires_review(self):
  self.write(self.default/'example.sls','#!py\n# native language changed\n')
  with self.assertRaises(ValueError):m.render('',sls='example')
 def test_standard_native_shebang_is_preserved(self):
  text='#!jinja|yaml\n# native\n';self.write(self.default/'example.sls',text);self.assertEqual(m.render('',sls='example').read(),text)
 def test_native_pipeline_receives_readable_stream(self):
  self.write(self.default/'example.sls','file: value\n');r=m.render('',sls='example');self.assertTrue(callable(r.read));self.assertEqual(r.read(),'file: value\n')
if __name__=='__main__':unittest.main()
