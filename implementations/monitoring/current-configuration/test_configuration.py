import copy,json,os,pathlib,stat,tempfile,types,unittest
import configuration_validation as v
import configuration_forwarding as f
class Policy(unittest.TestCase):
 def meta(self,mode=0o644,uid=0,gid=0):return types.SimpleNamespace(st_mode=stat.S_IFREG|mode,st_uid=uid,st_gid=gid,st_nlink=1)
 def test_removed_unit_not_runtime_candidate(self):
  rows=[{'path':'/etc/systemd/system/missing.service'},{'path':'/etc/systemd/system/active.service'}]
  def inspect(p):
   if 'missing' in p:raise FileNotFoundError()
   return self.meta()
  self.assertEqual(v.unit_names(rows,inspect)[0],['active.service'])
 def test_no_present_units_not_pass(self):
  with self.assertRaises(v.Review):v.unit_names([],lambda p:self.meta())
 def test_unsafe_unit_rejected(self):
  with self.assertRaises(v.Review):v.unit_names([{'path':'/etc/systemd/system/a.service'}],lambda p:self.meta(0o666))
 def test_unit_path_traversal_rejected(self):
  with self.assertRaises(v.Review):v.unit_names([{'path':'/etc/systemd/system/../a.service'}],lambda p:self.meta())
 def test_dropins_are_same_owner(self):
  rows=[{'path':'/etc/systemd/system/a.service.d/first.conf'},{'path':'/etc/systemd/system/a.service.d/second.conf'}];self.assertEqual(v.unit_names(rows,lambda p:self.meta())[0],['a.service'])
 def test_mirror_and_checks(self):self.assertEqual(v.parse_freshclam('# Example\nDatabaseMirror database.clamav.net\nChecks 12\n'),12)
 def test_unknown_or_duplicate_antivirus_options_review(self):
  for text in ['DatabaseMirror database.clamav.net\nChecks 12\nChecks 2','DatabaseMirror example.invalid\nChecks 12','DatabaseMirror database.clamav.net\nChecks 0','DatabaseMirror database.clamav.net\nChecks 12\nUnknown yes']:
   with self.assertRaises(v.Review):v.parse_freshclam(text)
 def test_public_account_metadata(self):self.assertEqual(v.account_permissions(lambda p:self.meta(0 if p in ['/etc/shadow','/etc/gshadow'] else 0o644),lambda p:[])['protected_account_files'],6)
 def test_shadow_group_read_requires_review(self):
  with self.assertRaises(v.Review):v.account_permissions(lambda p:self.meta(0o640),lambda p:[])
 def test_extended_acl_requires_review(self):
  with self.assertRaises(v.Review):v.account_permissions(lambda p:self.meta(),lambda p:['system.posix_acl_access'])
 def test_current_unit_discovery_does_not_need_aide_differences(self):
  with tempfile.TemporaryDirectory() as d:
   root=pathlib.Path(d);(root/'a.service').write_text('[Service]');(root/'a.timer').write_text('[Timer]');(root/'a.service.d').mkdir();(root/'a.service.d'/'guard.conf').write_text('[Service]');(root/'alias.service').symlink_to(root/'a.service');self.assertEqual(len(v.local_unit_rows(root)),3)
 def test_zero_boot_marker_is_not_failed_boot(self):
  r=v.parse_grub('saved_entry=entry\nboot_success=0\nboot_indeterminate=17\n',lambda p:True,lambda p:self.meta());self.assertEqual(r['boot_success_marker'],0);self.assertTrue(r['saved_entry_present'])
 def test_absent_boot_entry_is_review(self):
  with self.assertRaises(v.Review):v.parse_grub('saved_entry=entry\nboot_success=1',lambda p:False,lambda p:self.meta())
 def test_boot_path_escape_rejected(self):
  with self.assertRaises(v.Review):v.parse_grub('saved_entry=../../escape\nboot_success=1',lambda p:True,lambda p:self.meta())
 def test_duplicate_boot_variable_rejected(self):
  with self.assertRaises(v.Review):v.parse_grub('saved_entry=entry\nboot_success=1\nboot_success=0',lambda p:True,lambda p:self.meta())
 def test_symlink_configuration_not_read(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'link';p.symlink_to('/etc/passwd')
   with self.assertRaises(OSError):v.safe_file(p)
class Forwarding(unittest.TestCase):
 def setUp(self):
  self.now=1000000;self.d={'schema_version':1,'observed_at':self.now,'baseline_accepted':False,'historical_changes_approved':False,'state':'passed','units':{'state':'passed','observed_at':self.now,'unit_definitions':18,'local_fragments':18,'manager_reload_required':False},'antivirus':{'state':'passed','observed_at':self.now,'checks_per_day':12,'signature_age_seconds':100,'update_daemon_active_enabled':True,'official_mirror':True},'account_permissions':{'state':'passed','observed_at':self.now,'protected_account_files':6,'credential_values_read':False},'boot_metadata':{'state':'passed','observed_at':self.now,'boot_success_marker':0,'boot_indeterminate_present':True,'saved_entry_present':True,'boot_configuration_changed':False}}
 def test_safe_projection(self):
  self.d['units']['raw_details']='must not cross boundary';out=f.configuration_evidence(self.d,self.now);self.assertTrue(out['available']);self.assertNotIn('raw_details',str(out))
 def test_stale_and_future(self):
  for stamp in [self.now-36*3600-1,self.now+1]:self.d['observed_at']=stamp;self.assertFalse(f.configuration_evidence(self.d,self.now)['available'])
 def test_boolean_count_rejected(self):self.d['units']['unit_definitions']=True;self.assertFalse(f.configuration_evidence(self.d,self.now)['available'])
 def test_historical_acceptance_rejected(self):self.d['historical_changes_approved']=True;self.assertFalse(f.configuration_evidence(self.d,self.now)['available'])
 def test_inactive_update_owner_rejected(self):self.d['antivirus']['update_daemon_active_enabled']=False;self.assertFalse(f.configuration_evidence(self.d,self.now)['available'])
 def test_fixed_failure_reason_forwarded(self):
  self.d['state']='review_required';self.d['units'].update(state='review_required',reason='manager_definition_stale');out=f.configuration_evidence(self.d,self.now);self.assertFalse(out['available']);self.assertEqual(out['units']['reason'],'manager_definition_stale')
 def test_arbitrary_failure_reason_not_forwarded(self):
  self.d['state']='review_required';self.d['units'].update(state='review_required',reason='untrusted details');self.assertNotIn('untrusted details',str(f.configuration_evidence(self.d,self.now)))
 def test_unknown_state_rejected(self):self.d['units']['state']='ignored';self.assertFalse(f.configuration_evidence(self.d,self.now)['available'])
 def test_inconsistent_success_rejected(self):self.d['units']['state']='review_required';self.assertFalse(f.configuration_evidence(self.d,self.now)['available'])
if __name__=='__main__':unittest.main()
