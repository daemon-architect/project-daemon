import copy,hashlib,json,pathlib,sys,tempfile,unittest
sys.path.insert(0,str(pathlib.Path(__file__).parent))
import provenance_context as p
import context_forwarding as f
import build_ca_reference as b
import install_context as i
import patch_context as patch
class ContextTests(unittest.TestCase):
 def setUp(self):
  self.ref=json.loads(pathlib.Path(__file__).with_name('ca-retirement-reference.json').read_text());self.paths=self.ref['retired_paths'];pem=[x for x in self.paths if x.endswith('.pem')];self.hashes=dict(zip(pem,[r['pem_sha512'] for r in self.ref['historical_public_certificates']]))
 def test_pinned_reference(self):self.assertEqual(hashlib.sha256(pathlib.Path(__file__).with_name('ca-retirement-reference.json').read_bytes()).hexdigest(),p.REFERENCE_SHA256)
 def test_exact_retirement(self):self.assertEqual(p.ca_partition(self.paths,self.hashes,self.ref)['retired_paths'],175)
 def test_unrecognized_missing_path(self):
  with self.assertRaises(p.EvidenceError):p.ca_partition(self.paths+['/etc/pki/unknown'],self.hashes,self.ref)
 def test_wrong_original_bytes(self):
  self.hashes[next(iter(self.hashes))]='0'*128
  with self.assertRaises(p.EvidenceError):p.ca_partition(self.paths,self.hashes,self.ref)
 def test_duplicate_original_bytes(self):
  keys=list(self.hashes);self.hashes[keys[0]]=self.hashes[keys[1]]
  with self.assertRaises(p.EvidenceError):p.ca_partition(self.paths,self.hashes,self.ref)
 def test_missing_baseline_record(self):
  self.hashes.pop(next(iter(self.hashes)))
  with self.assertRaises(p.EvidenceError):p.ca_partition(self.paths,self.hashes,self.ref)
 def test_completed_transition(self):self.assertTrue(p.completed_transition([(3,'old','v','noarch',7,1,1,5),(3,'new','v','noarch',6,1,1,5)],'old-v','new-v'))
 def test_incomplete_or_other_transaction(self):
  for rows in [[(3,'old','v','noarch',7,1,1,5),(3,'new','v','noarch',6,0,1,5)],[(2,'old','v','noarch',7,1,1,5),(3,'new','v','noarch',6,1,1,5)]]:self.assertFalse(p.completed_transition(rows,'old-v','new-v'))
 def logs(self):return '\n'.join('date|Info|'+x for x in ['UpdateApp|Starting Prowlarr Update Client','InstallUpdateService|Updating Prowlarr from version 2.6.5.5623 to version 2.7.0.5723','InstallUpdateService|Copying new files to target folder','UpdateApp|Update completed successfully'])
 def test_exact_log_sequence(self):self.assertTrue(p.log_sequence(self.logs(),'2.7.0.5723'))
 def test_out_of_order_log(self):self.assertFalse(p.log_sequence('\n'.join(reversed(self.logs().splitlines())),'2.7.0.5723'))
 def test_wrong_release_log(self):self.assertFalse(p.log_sequence(self.logs(),'2.7.1.1'))
 def test_forged_source_substring(self):self.assertFalse(p.log_sequence(self.logs().replace('|UpdateApp|','|Other|UpdateApp '),'2.7.0.5723'))
 def test_duplicate_success(self):self.assertFalse(p.log_sequence(self.logs()+'\ndate|Info|UpdateApp|Update completed successfully','2.7.0.5723'))
 def rows(self):return [{'relative_path':'runtime/'+str(n),'state':'matches'} for n in range(512)]+[{'relative_path':'Prowlarr.Update/'+str(n),'state':'missing'} for n in range(242)]
 def test_layout(self):self.assertEqual(p.layout_partition(self.rows())['runtime_matches'],512)
 def test_runtime_missing(self):
  rows=self.rows();rows[0]['state']='missing'
  with self.assertRaises(p.EvidenceError):p.layout_partition(rows)
 def test_different_runtime(self):
  rows=self.rows();rows[0]['state']='different'
  with self.assertRaises(p.EvidenceError):p.layout_partition(rows)
 def test_duplicate_or_traversal(self):
  for name in ['../escape','/absolute','runtime/1']:
   rows=self.rows();rows[0]['relative_path']=name
   with self.assertRaises(p.EvidenceError):p.layout_partition(rows)
 def test_symlink_rejected(self):
  with tempfile.TemporaryDirectory() as d:
   a=pathlib.Path(d)/'a';a.write_text('text');a.chmod(0o600);q=pathlib.Path(d)/'b';q.symlink_to(a)
   with self.assertRaises(OSError):p.protected(q,100,(a.stat().st_uid,))
 def test_payload_invalid_or_limit(self):
  for raw in [b'',b'not cpio',b'0'*(32*1024**2+1)]:
   with self.assertRaises(b.EvidenceError):b.public_source(raw)
 def test_no_private_material(self):
  with self.assertRaises(b.EvidenceError):b.certificates(b'PRIVATE KEY')
 def test_installer_requires_exact_base(self):
  with self.assertRaises(ValueError):i.candidate(b'unknown worker')
class BoundaryTests(unittest.TestCase):
 def setUp(self):
  self.now=1000000;self.ca={'state':'signed_package_retirement','observed_at':self.now,'retired_paths':175,'historical_pem_matches':35,'associated_hash_aliases':140,'baseline_accepted':False,'current_trust_packages_verified':True,'completed_upgrade_verified':True,'original_baseline_unchanged':True};self.value={'schema_version':1,'observed_at':self.now,'baseline_accepted':False,'certificate_retirement':self.ca,'publisher_layout':{'state':'not_applicable','baseline_accepted':False}}
 def test_boundary_whitelist(self):
  self.value['raw_detail']='must stay local';self.ca['raw_detail']='must stay local';out=f.provenance_context_evidence(self.value,self.now);self.assertTrue(out['available']);self.assertNotIn('raw_detail',str(out))
 def test_stale_or_future(self):
  for at in [self.now-36*3600-1,self.now+1]:self.value['observed_at']=at;self.assertFalse(f.provenance_context_evidence(self.value,self.now)['available'])
 def test_boolean_counts(self):self.ca['historical_pem_matches']=True;self.assertFalse(f.provenance_context_evidence(self.value,self.now)['available'])
 def test_missing_verification(self):self.ca['completed_upgrade_verified']=False;self.assertFalse(f.provenance_context_evidence(self.value,self.now)['available'])
 def test_unknown_context_never_clean(self):self.ca['state']='review_required';self.assertFalse(f.provenance_context_evidence(self.value,self.now)['available'])
 def test_baseline_acceptance_rejected(self):self.value['baseline_accepted']=True;self.assertFalse(f.provenance_context_evidence(self.value,self.now)['available'])
 def test_unreviewed_layout_rejected(self):self.value['publisher_layout']={'state':'all_clear','baseline_accepted':False};self.assertFalse(f.provenance_context_evidence(self.value,self.now)['available'])
 def test_old_layout_reference_rejected(self):
  self.value['publisher_layout']={'state':'native_update_layout_consistent','observed_at':self.now,'reference_observed_at':self.now-48*3600-1,'update_log_modified_at':1,'runtime_matches':512,'updater_missing':242,'baseline_accepted':False};self.assertFalse(f.provenance_context_evidence(self.value,self.now)['available'])
 def test_patch_rejects_unknown_base(self):
  for fn in [patch.patch_script,patch.patch_index]:
   with self.assertRaises(ValueError):fn('unknown source')
if __name__=='__main__':unittest.main()
