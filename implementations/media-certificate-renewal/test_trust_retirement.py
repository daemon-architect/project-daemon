import unittest,tempfile,pathlib,types,os,gzip,base64,hashlib
from trust_retirement import export_catalog,baseline_digests,classify,EvidenceError
class Catalog(unittest.TestCase):
 def test_export_uses_only_new_file_in_private_scratch_and_no_overwrite_flag(self):
  with tempfile.TemporaryDirectory() as tmp:
   work=pathlib.Path(tmp)
   def run(args,**kw):
    self.assertNotIn('--overwrite',args);self.assertEqual(pathlib.Path(args[-1]),work/'distrusted.pem');self.assertNotIn('/dev/stdout',args);(work/'distrusted.pem').write_bytes(b'');(work/'distrusted.pem').chmod(0o600);return types.SimpleNamespace(returncode=0)
   self.assertEqual(export_catalog(work,run),b'')
 def test_existing_destination_never_overwritten(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=pathlib.Path(tmp);(p/'distrusted.pem').write_bytes(b'preserve')
   with self.assertRaises(EvidenceError):export_catalog(p,lambda *a,**kw:self.fail('No export expected'))
 def test_device_directory_or_shared_scratch_rejected(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=pathlib.Path(tmp);p.chmod(0o755)
   with self.assertRaises(EvidenceError):export_catalog(p,lambda *a,**kw:self.fail('No export expected'))
 def test_symlink_scratch_rejected(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=pathlib.Path(tmp);q=p/'link';q.symlink_to(p)
   with self.assertRaises(EvidenceError):export_catalog(q,lambda *a,**kw:self.fail('No export expected'))
 def test_no_selected_hash_or_empty_catalog_cannot_attribute_missing_roots(self):
  p=['/etc/pki/ca-trust/extracted/pem/directory-hash/example.pem','/etc/pki/tls/certs/1234abcd.0'];self.assertEqual(classify(p,0,set(),0)['state'],'review_required')
 def test_bounded_attribution_never_accepts_baseline_or_current_distrusted_trust(self):
  p=['/etc/pki/ca-trust/extracted/pem/directory-hash/example.pem','/etc/pki/tls/certs/1234abcd.0'];r=classify(p,1,{'1234abcd'},0);self.assertEqual(r['state'],'bounded_distrust_attribution');self.assertFalse(r['baseline_accepted']);self.assertEqual(classify(p,1,{'1234abcd'},1)['state'],'review_required')
 def test_baseline_parser_returns_only_explicit_public_certificate_selection(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=pathlib.Path(tmp)/'baseline.gz';digest=hashlib.sha512(b'public certificate fixture').digest();name='/etc/pki/example.pem'
   with gzip.open(p,'wt') as f:f.write('@@db_spec name sha512\n/example/unrelated IGNORED\n'+name+' '+base64.b64encode(digest).decode()+'\n')
   self.assertEqual(baseline_digests(p,{name}),{name:digest})
 def test_invalid_selected_baseline_digest_rejected(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=pathlib.Path(tmp)/'baseline.gz'
   with gzip.open(p,'wt') as f:f.write('@@db_spec name sha512\n/etc/pki/example.pem INVALID\n')
   with self.assertRaises(EvidenceError):baseline_digests(p,{'/etc/pki/example.pem'})
if __name__=='__main__':unittest.main()
