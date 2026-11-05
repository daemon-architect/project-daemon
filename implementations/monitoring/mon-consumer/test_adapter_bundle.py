import importlib.util,pathlib,json,tempfile,hashlib,unittest,os
ROOT=pathlib.Path(__file__).parent/'adapter-bundle';s=importlib.util.spec_from_file_location('adapter_renderer',ROOT/'render_adapter.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class AdapterTests(unittest.TestCase):
 def fixture(self,tmp):
  p=pathlib.Path(tmp)/'bundle';p.mkdir();profile={'literals':{'LITERAL_001':'print(1)\n','LITERAL_002':'[Service]\nUser=example\n'}};rows=[]
  for i,(name,mode) in enumerate(m.EXPECTED.items(),1):
   key='LITERAL_'+str(i).zfill(3);source='unit.service.in' if name.endswith('.service') else 'worker.py.in';data='{{'+key+'}}';(p/source).write_text(data);rows.append({'path':name,'mode':mode,'source':source,'sha256':hashlib.sha256(data.encode()).hexdigest(),'rendered_sha256':hashlib.sha256(profile['literals'][key].encode()).hexdigest()})
  (p/'BUNDLE.json').write_text(json.dumps({'schema_version':1,'literal_types':{k:'STRING' for k in profile['literals']},'files':rows}));return p,profile
 def test_roundtrip(self):
  with tempfile.TemporaryDirectory() as tmp:
   p,v=self.fixture(tmp);self.assertEqual(len(m.prepare(p,v)),2)
 def test_changed_literal(self):
  with tempfile.TemporaryDirectory() as tmp:
   p,v=self.fixture(tmp);v['literals']['LITERAL_001']='different'
   with self.assertRaisesRegex(m.Refuse,'rendered_digest'):m.prepare(p,v)
 def test_missing_literal(self):
  with tempfile.TemporaryDirectory() as tmp:
   p,v=self.fixture(tmp);v['literals'].pop('LITERAL_001')
   with self.assertRaises(m.Refuse):m.prepare(p,v)
 def test_template_tamper(self):
  with tempfile.TemporaryDirectory() as tmp:
   p,v=self.fixture(tmp);(p/'worker.py.in').write_text('other')
   with self.assertRaisesRegex(m.Refuse,'template_digest'):m.prepare(p,v)
 def test_template_symlink(self):
  with tempfile.TemporaryDirectory() as tmp:
   p,v=self.fixture(tmp);(p/'worker.py.in').unlink();(p/'worker.py.in').symlink_to(p/'unit.service.in')
   with self.assertRaisesRegex(m.Refuse,'template_type_or_bound'):m.prepare(p,v)
 def test_no_overwrite(self):
  with tempfile.TemporaryDirectory() as tmp:
   p,v=self.fixture(tmp);out=pathlib.Path(tmp)/'new';self.assertEqual(m.render(p,v,out)['files'],2)
   with self.assertRaises(m.Refuse):m.render(p,v,out)
 def test_target_refusal(self):
  with tempfile.TemporaryDirectory() as tmp:
   p,v=self.fixture(tmp);d=json.loads((p/'BUNDLE.json').read_text());d['files'][0]['path']='/etc/shadow';(p/'BUNDLE.json').write_text(json.dumps(d))
   with self.assertRaisesRegex(m.Refuse,'file_scope'):m.prepare(p,v)
 def test_actual_template_coverage(self):
  d=json.loads((ROOT/'BUNDLE.json').read_text());keys=[]
  for r in d['files']:
   b=(ROOT/r['source']).read_bytes();self.assertEqual(hashlib.sha256(b).hexdigest(),r['sha256']);keys+=m.MARK.findall(b.decode())
  self.assertEqual(len(keys),len(set(keys)));self.assertEqual(set(keys),set(d['literal_types']));self.assertEqual(len(keys),80)
if __name__=='__main__':unittest.main()
