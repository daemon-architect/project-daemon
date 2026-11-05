import copy,hashlib,importlib.util,json,pathlib,tempfile,unittest
spec=importlib.util.spec_from_file_location('renderer',pathlib.Path(__file__).with_name('render.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);ROOT=pathlib.Path(__file__).parent
D=json.loads((ROOT/'BUNDLE.json').read_text());PROFILE={k:'192.0.2.1' if v=='ipv4' else '192.0.2.1:9090' if v=='endpoint' else 'example' for k,v in D['bindings'].items()}
class RenderTests(unittest.TestCase):
 def test_bundle_complete(self):self.assertEqual(len(m.prepare(ROOT,PROFILE)),10)
 def test_missing_binding(self):
  p=PROFILE.copy();p.pop(next(iter(p)))
  with self.assertRaises(m.Refuse):m.prepare(ROOT,p)
 def test_injection(self):
  p=PROFILE.copy();p[next(iter(p))]='safe\nAuthorization: bad'
  with self.assertRaises(m.Refuse):m.prepare(ROOT,p)
 def test_bad_endpoint(self):
  p=PROFILE.copy();p[next(k for k,v in D['bindings'].items() if v=='endpoint')]='192.0.2.1:99999'
  with self.assertRaises(m.Refuse):m.prepare(ROOT,p)
 def test_bad_ipv4(self):
  p=PROFILE.copy();p[next(k for k,v in D['bindings'].items() if v=='ipv4')]='999.0.0.1'
  with self.assertRaises(m.Refuse):m.prepare(ROOT,p)
 def test_new_prefix_only(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=pathlib.Path(tmp);out=root/'new';r=m.render(ROOT,PROFILE,out);self.assertEqual(r['files'],10)
   with self.assertRaises(m.Refuse):m.render(ROOT,PROFILE,out)
 def test_source_digest_and_symlink(self):
  import shutil
  with tempfile.TemporaryDirectory() as tmp:
   root=pathlib.Path(tmp)/'bundle';shutil.copytree(ROOT,root);f=root/D['files'][0]['source'];f.write_text('different')
   with self.assertRaisesRegex(m.Refuse,'source_digest'):m.prepare(root,PROFILE)
   f.unlink();f.symlink_to(ROOT/D['files'][0]['source'])
   with self.assertRaisesRegex(m.Refuse,'source_symlink'):m.prepare(root,PROFILE)
 def test_relative_output(self):
  with self.assertRaises(m.Refuse):m.render(ROOT,PROFILE,'relative')
if __name__=='__main__':unittest.main()
