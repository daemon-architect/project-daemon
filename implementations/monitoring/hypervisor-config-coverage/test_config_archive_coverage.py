import io,json,pathlib,tarfile,tempfile,unittest
from unittest.mock import patch
import config_archive_coverage as c
class Coverage(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.b=pathlib.Path(self.tmp.name)
  for name in c.BASE:
   p=self.b/name;p.parent.mkdir(parents=True,exist_ok=True)
   if name in ['etc/network/interfaces','etc/hosts','etc/hostname']:p.write_text('source /etc/network/interfaces.d/*\n' if name=='etc/network/interfaces' else 'test\n')
   else:p.mkdir()
  for name in c.ADDITIONAL:(self.b/name).mkdir(parents=True)
  for name in ['etc/pve/storage.cfg','usr/local/lib/daemon/config_archive_coverage.py','etc/systemd/system/daemon-test.service.d/check.conf','usr/local/sbin/daemon-test']:
   p=self.b/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('# synthetic configuration\n')
 def tearDown(self):self.tmp.cleanup()
 def archive(self,mutate=lambda d:d,omit=(),extras=()):
  selected,meta=c.plan(self.b);meta=mutate(meta);out=io.BytesIO()
  with tarfile.open(fileobj=out,mode='w:gz') as a:
   for p in selected:
    if not any(p==x or p.startswith(x+'/') for x in omit):a.add(self.b/p,arcname=p,filter=lambda m: None if any(m.name==x or m.name.startswith(x+'/') for x in omit) else m)
   body=json.dumps(meta).encode();m=tarfile.TarInfo(c.MANIFEST);m.size=len(body);a.addfile(m,io.BytesIO(body))
   for name in extras:m=tarfile.TarInfo(name);m.size=1;a.addfile(m,io.BytesIO(b'x'))
  out.seek(0);return tarfile.open(fileobj=out,mode='r:gz')
 def test_empty_include_directory_and_real_dropin_are_captured(self):
  with self.archive() as a:r=c.validate(a)
  self.assertTrue(r['network_includes_verified']);self.assertTrue(r['shared_modules_verified']);self.assertEqual(r['unit_dropin_directories_verified'],1);self.assertFalse(r['system_restore_tested'])
 def test_populated_network_include_is_present(self):
  (self.b/'etc/network/interfaces.d/vlans').write_text('# synthetic VLAN definitions\n')
  with self.archive() as a:self.assertIn('etc/network/interfaces.d/vlans',a.getnames());c.validate(a)
 def test_missing_directory_fails_before_export(self):
  (self.b/'etc/network/interfaces.d').rmdir()
  with self.assertRaises(ValueError):c.plan(self.b)
 def test_unknown_transitive_network_include_requires_review(self):
  (self.b/'etc/network/interfaces').write_text('source /root/other-network/*\n')
  with self.assertRaises(ValueError):c.plan(self.b)
 def test_linked_automation_input_requires_review(self):
  (self.b/'etc/systemd/system/daemon-link.service').symlink_to('/outside')
  with self.assertRaises(ValueError):c.plan(self.b)
 def test_old_backup_cannot_claim_new_coverage(self):
  out=io.BytesIO()
  with tarfile.open(fileobj=out,mode='w') as a:a.add(self.b/'etc/network/interfaces',arcname='etc/network/interfaces')
  out.seek(0)
  with tarfile.open(fileobj=out) as a:
   with self.assertRaises(ValueError):c.validate(a)
 def test_missing_declared_directory_rejected(self):
  with self.archive(omit=['etc/network/interfaces.d']) as a:
   with self.assertRaises(ValueError):c.validate(a)
 def test_missing_critical_storage_config_rejected(self):
  with self.archive(omit=['etc/pve/storage.cfg']) as a:
   with self.assertRaises(ValueError):c.validate(a)
 def test_missing_shared_helper_rejected(self):
  with self.archive(omit=['usr/local/lib/daemon/config_archive_coverage.py']) as a:
   with self.assertRaises(ValueError):c.validate(a)
 def test_traversal_rejected_without_extracting(self):
  with self.archive(extras=['../bad']) as a:
   with self.assertRaises(ValueError):c.validate(a)
 def test_unknown_schema_rejected(self):
  with self.archive(mutate=lambda d:{**d,'schema':'unknown'}) as a:
   with self.assertRaises(ValueError):c.validate(a)
 def test_duplicate_member_rejected(self):
  with self.archive(extras=['etc/network/interfaces']) as a:
   with self.assertRaises(ValueError):c.validate(a)
 def test_receipt_replace_failure_preserves_previous_result(self):
  p=self.b/'receipt.json';p.write_text('{"success":true}')
  with patch.object(c.os,'replace',side_effect=OSError('simulated replacement failure')):
   with self.assertRaises(OSError):c.write_receipt(p,{'success':False})
  self.assertEqual(json.loads(p.read_text()),{'success':True});self.assertEqual(list(self.b.glob('.receipt.json.*')),[])
if __name__=='__main__':unittest.main()
