import unittest,pathlib,tempfile,os,types
from unittest.mock import patch
import certificate_reloader as module
from certificate_reloader import reconcile,active_consumers,endpoint,CLIENTS,CheckFailed,Backend
class Fake:
 def __init__(self):self.events=[];self.files=True;self.matches=True;self.healthy=True;self.saved=False;self.unit_state='active'
 def guards(self):self.events.append('guard')
 def source_identity(self):self.events.append('source');return b'leaf'
 def properties(self,u):return {'LoadState':'loaded' if u==CLIENTS[1] else 'not-found','ActiveState':self.unit_state}
 def files_match(self):return self.files
 def served_identity_matches(self,units,identity):
  self.events.append('verify')
  if not self.healthy:raise CheckFailed('Bad HTTPS status')
  return self.matches
 def record(self,identity):self.events.append('record');return not self.saved
 def install(self):self.events.append('install');self.matches=True
 def restart(self,u):self.events.append('restart')
class Rotation(unittest.TestCase):
 def test_loaded_certificate_reconciles_receipt_without_restart(self):
  b=Fake();r=reconcile(b,True);self.assertTrue(r['receipt_reconciled']);self.assertFalse(r['application_restarted']);self.assertEqual(b.events,['guard','source','verify','record'])
 def test_current_receipt_remains_unchanged(self):
  b=Fake();b.saved=True;self.assertFalse(reconcile(b)['receipt_reconciled']);self.assertNotIn('restart',b.events)
 def test_reconcile_only_cannot_install_or_restart_for_mismatched_files(self):
  b=Fake();b.files=False
  with self.assertRaises(CheckFailed):reconcile(b,True)
  self.assertNotIn('install',b.events);self.assertNotIn('record',b.events)
 def test_reconcile_only_refuses_different_served_identity(self):
  b=Fake();b.matches=False
  with self.assertRaises(CheckFailed):reconcile(b,True)
  self.assertNotIn('restart',b.events)
 def test_http_failure_does_not_trigger_repeat_restart(self):
  b=Fake();b.healthy=False
  with self.assertRaises(CheckFailed):reconcile(b)
  self.assertEqual(b.events,['guard','source','verify'])
 def test_unknown_tls_failure_does_not_trigger_restart(self):
  b=Fake()
  def fail(*a):raise CheckFailed('TLS unavailable')
  b.served_identity_matches=fail
  with self.assertRaises(CheckFailed):reconcile(b)
  self.assertNotIn('restart',b.events)
 def test_actual_changed_files_keep_guard_install_restart_verify_record_order(self):
  b=Fake();b.files=False;r=reconcile(b);self.assertTrue(r['application_restarted']);self.assertEqual(b.events,['guard','source','guard','install','restart','verify','record'])
 def test_stopped_consumer_is_not_started(self):
  b=Fake();b.unit_state='inactive';self.assertEqual(reconcile(b)['status'],'waiting_for_active_consumers');self.assertNotIn('install',b.events)
 def test_failed_or_transitioning_consumer_stops(self):
  for state in ['failed','activating','deactivating']:
   b=Fake();b.unit_state=state
   with self.assertRaises(CheckFailed):reconcile(b)
   self.assertNotIn('restart',b.events)
 def test_privacy_failure_stops_before_certificate_reads(self):
  b=Fake()
  def fail():raise CheckFailed('Guard unavailable')
  b.guards=fail
  with self.assertRaises(CheckFailed):reconcile(b)
  self.assertEqual(b.events,[])
 def test_invalid_source_stops_before_install(self):
  b=Fake()
  def fail():raise CheckFailed('Source invalid')
  b.source_identity=fail
  with self.assertRaises(CheckFailed):reconcile(b)
  self.assertNotIn('install',b.events)
 def test_post_restart_failure_cannot_save_receipt(self):
  b=Fake();b.files=False;b.healthy=False
  with self.assertRaises(CheckFailed):reconcile(b)
  self.assertNotIn('record',b.events)
 def test_consumer_stopping_during_rotation_is_not_restarted(self):
  b=Fake();b.files=False
  def install():b.events.append('install');b.unit_state='inactive'
  b.install=install
  with self.assertRaises(CheckFailed):reconcile(b)
  self.assertNotIn('restart',b.events)
 def test_sab_uses_real_login_route_not_root_redirect(self):self.assertEqual(endpoint(CLIENTS[1]),(8443,'/login/',{'200','401'}))
 def test_unknown_consumer_and_public_destination_rejected(self):
  with self.assertRaises(CheckFailed):endpoint('other')
  with self.assertRaises(CheckFailed):Backend({'server_name':'example.invalid','address':'203.0.113.8'})
class SafeCopy(unittest.TestCase):
 def setup_files(self,tmp):
  root=pathlib.Path(tmp);cert=root/'source.crt';key=root/'source.key';cert.write_bytes(b'certificate fixture');key.write_bytes(b'<TEST_KEY_PLACEHOLDER>');dest=root/'tls';outside=root/'outside';outside.write_bytes(b'preserve');return cert,key,dest,outside
 def test_old_fixed_temporary_and_final_symlinks_cannot_overwrite_external_files(self):
  with tempfile.TemporaryDirectory() as tmp:
   cert,key,dest,outside=self.setup_files(tmp);dest.mkdir(mode=0o700);(dest/'tls.key.new').symlink_to(outside);(dest/'tls.key').symlink_to(outside);user=types.SimpleNamespace(pw_uid=os.getuid(),pw_gid=os.getgid())
   with patch.object(module,'CERT',cert),patch.object(module,'KEY',key),patch.object(module,'DEST',dest),patch.object(module.pwd,'getpwnam',return_value=user):Backend({'server_name':'example.invalid','address':'192.168.1.2'}).install()
   self.assertEqual(outside.read_bytes(),b'preserve');self.assertFalse((dest/'tls.key').is_symlink());self.assertEqual((dest/'tls.key').read_bytes(),b'<TEST_KEY_PLACEHOLDER>');self.assertEqual((dest/'tls.key').stat().st_mode&0o777,0o600)
 def test_symlink_destination_directory_is_rejected_without_writes(self):
  with tempfile.TemporaryDirectory() as tmp:
   cert,key,dest,outside=self.setup_files(tmp);directory=pathlib.Path(tmp)/'outside-dir';directory.mkdir();dest.symlink_to(directory);user=types.SimpleNamespace(pw_uid=os.getuid(),pw_gid=os.getgid())
   with patch.object(module,'CERT',cert),patch.object(module,'KEY',key),patch.object(module,'DEST',dest),patch.object(module.pwd,'getpwnam',return_value=user):
    with self.assertRaises(OSError):Backend({'server_name':'example.invalid','address':'192.168.1.2'}).install()
   self.assertEqual(list(directory.iterdir()),[])
if __name__=='__main__':unittest.main()
