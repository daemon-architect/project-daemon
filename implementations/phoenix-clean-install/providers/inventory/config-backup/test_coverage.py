import importlib.util,hashlib,io,json,pathlib,tarfile,tempfile,unittest
B=pathlib.Path(__file__).parent
spec=importlib.util.spec_from_file_location('coverage_v3',B/'config_archive_coverage.py');c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
spec=importlib.util.spec_from_file_location('backup_view_v3',B.parent.parent/'model/payload/usr/local/lib/daemon/hypervisor_backup_view.py');view=importlib.util.module_from_spec(spec);spec.loader.exec_module(view)
class FixedReaderArchiveContracts(unittest.TestCase):
 def fixture(self,root):
  root=pathlib.Path(root)
  for n in c.BASE+c.ADDITIONAL+['etc/systemd/system','usr/local/sbin']:
   p=root/n
   if n in ['etc/network/interfaces','etc/hosts','etc/hostname']:p.parent.mkdir(parents=True,exist_ok=True);p.write_text('fixture')
   else:p.mkdir(parents=True,exist_ok=True)
  (root/'etc/network/interfaces').write_text('source /etc/network/interfaces.d/*\n');(root/'etc/pve/storage.cfg').write_text('# fixture\n');(root/'usr/local/lib/daemon/config_archive_coverage.py').write_text('# fixture\n');(root/c.FIXED_READERS[0]).write_text('# fixed reader fixture\n');(root/c.FIXED_READERS[0]).chmod(0o644)
  return root
 def archive(self,root,mutate=None,legacy=False):
  selected,meta=c.plan(root);files={}
  for n in selected:
   p=root/n;files[n]=(b'',True,p.stat().st_mode&0o777)
   if p.is_dir():
    for q in p.rglob('*'):
     name=str(q.relative_to(root));files[name]=(b'' if q.is_dir() else q.read_bytes(),q.is_dir(),q.stat().st_mode&0o777)
   else:files[n]=(p.read_bytes(),False,p.stat().st_mode&0o777)
  if legacy:meta['schema']=c.LEGACY_SCHEMA;meta.pop('fixed_readers');meta['selected_paths']=[n for n in selected if n!='usr/local/libexec'];files={n:v for n,v in files.items() if not n.startswith('usr/local/libexec')}
  if mutate:mutate(files,meta)
  files[c.MANIFEST]=(json.dumps(meta).encode(),False,0o600);raw=io.BytesIO()
  with tarfile.open(fileobj=raw,mode='w') as archive:
   for name,(data,directory,mode) in files.items():
    item=tarfile.TarInfo(name);item.uid=0;item.mode=mode;item.type=tarfile.DIRTYPE if directory else tarfile.REGTYPE;item.size=len(data);archive.addfile(item,io.BytesIO(data) if not directory else None)
  raw.seek(0);return tarfile.open(fileobj=raw,mode='r:')
 def test_real_declared_reader_digest_and_current_coverage_are_required(self):
  with tempfile.TemporaryDirectory() as folder:
   root=self.fixture(folder)
   with self.archive(root) as a:r=c.validate(a)
   self.assertTrue(r['fixed_readers_verified']);self.assertTrue(r['current_input_coverage_verified']);self.assertEqual(r['fixed_reader_count'],1)
 def test_missing_reader_refuses_current_archive(self):
  with tempfile.TemporaryDirectory() as folder:
   root=self.fixture(folder)
   with self.archive(root,lambda f,m:f.pop(c.FIXED_READERS[0])) as a:
    with self.assertRaises(ValueError):c.validate(a)
 def test_changed_reader_cannot_pass_manifest(self):
  with tempfile.TemporaryDirectory() as folder:
   root=self.fixture(folder)
   def mutate(f,m):f[c.FIXED_READERS[0]]=(b'changed',False,0o644)
   with self.archive(root,mutate) as a:
    with self.assertRaises(ValueError):c.validate(a)
 def test_unsafe_writable_reader_refuses_export(self):
  with tempfile.TemporaryDirectory() as folder:
   root=self.fixture(folder);(root/c.FIXED_READERS[0]).chmod(0o666)
   with self.assertRaises(ValueError):c.plan(root)
 def test_legacy_archive_integrity_does_not_become_current_reader_coverage(self):
  with tempfile.TemporaryDirectory() as folder:
   root=self.fixture(folder)
   with self.archive(root,legacy=True) as a:r=c.validate(a)
   self.assertEqual(r['coverage_schema'],c.LEGACY_SCHEMA);self.assertFalse(r['fixed_readers_verified']);self.assertFalse(r['current_input_coverage_verified'])
 def test_model_requires_current_reader_coverage(self):
  r={k:True for k in ['success','encrypted','decryption_verified','archive_integrity_verified','network_includes_verified','shared_modules_verified','fixed_readers_verified','current_input_coverage_verified']};r.update(coverage_schema=c.SCHEMA,unit_dropin_directories_verified=0);self.assertEqual(view.backup_status(r,True)[0],'verified');r['fixed_readers_verified']=False;self.assertEqual(view.backup_status(r,True)[0],'unknown')
if __name__=='__main__':unittest.main()
