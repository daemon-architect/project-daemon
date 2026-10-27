import json, os, pathlib, sqlite3, tempfile, unittest
from unittest import mock
from seerr_transaction import Transaction, snapshot, validate_layout

class TransactionTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.root=pathlib.Path(self.tmp.name)
  self.data=self.root/'data';self.data.mkdir(mode=0o700);(self.data/'db').mkdir(mode=0o700)
  (self.data/'settings.json').write_text('{"configured":true}')
  with sqlite3.connect(self.data/'db/db.sqlite3') as db:db.execute('CREATE TABLE evidence (value TEXT)');db.execute("INSERT INTO evidence VALUES ('retained')")
  self.state=self.root/'state';self.state.mkdir(mode=0o700);self.drop=self.root/'release.conf'
  self.events=[];self.fail_target=False;self.snapshot_failure=False;self.interrupt=False
  self.tx=Transaction(self.state,self.data,self.drop,os.getuid(),os.getgid(),self.run_command,self.health)
 def tearDown(self):self.tmp.cleanup()
 def run_command(self,args,**kw):
  self.events.append(args)
  if args[:3]==['systemctl','start','seerr'] and self.drop.exists():
   with sqlite3.connect(self.data/'db/db.sqlite3') as db:db.execute("UPDATE evidence SET value='migrated'")
   if self.interrupt:raise KeyboardInterrupt()
 def health(self,expected=None,**kw):
  if self.fail_target and expected=='3.5.1':raise RuntimeError('Injected target readiness failure')
  return {'version':expected,'public_settings':True}
 def switch(self):return self.tx.switch(self.root/'candidate','3.5.0','3.5.1',lambda:None)
 def value(self):
  with sqlite3.connect(self.data/'db/db.sqlite3') as db:return db.execute('SELECT value FROM evidence').fetchone()[0]
 def test_accepts_only_after_health_and_preserves_complete_snapshot(self):
  r=self.switch();self.assertEqual(r['health']['version'],'3.5.1');self.assertEqual(self.value(),'migrated')
  self.assertEqual(json.loads(self.tx.journal.read_text())['phase'],'accepted');self.assertTrue((pathlib.Path(r['backup'])/'data/manifest.json').exists())
 def test_failed_migration_restores_database_and_absent_original_selection(self):
  self.fail_target=True
  with self.assertRaises(RuntimeError):self.switch()
  self.assertEqual(self.value(),'retained');self.assertFalse(self.drop.exists());self.assertEqual(json.loads(self.tx.journal.read_text())['phase'],'rolled_back')
 def test_existing_selection_restored_byte_for_byte(self):
  original=b'[Service]\nWorkingDirectory=/old/app\n';self.drop.write_bytes(original);self.fail_target=True
  with self.assertRaises(RuntimeError):self.switch()
  self.assertEqual(self.drop.read_bytes(),original)
 def test_snapshot_failure_restarts_original_without_restoring_incomplete_backup(self):
  with mock.patch('seerr_transaction.snapshot',side_effect=TimeoutError('deadline')):
   with self.assertRaises(TimeoutError):self.switch()
  self.assertFalse(self.drop.exists());self.assertEqual(self.value(),'retained');self.assertIn(['systemctl','start','seerr'],self.events)
 def test_external_interruption_recovered_from_persisted_journal(self):
  self.interrupt=True
  with self.assertRaises(KeyboardInterrupt):self.switch()
  self.assertEqual(json.loads(self.tx.journal.read_text())['phase'],'starting')
  self.interrupt=False;result=self.tx.recover()
  self.assertEqual(result['state'],'rolled_back');self.assertEqual(self.value(),'retained');self.assertFalse(self.drop.exists())
 def test_unknown_state_blocks_before_any_service_command(self):
  (self.data/'new-state').mkdir()
  with self.assertRaises(ValueError):self.switch()
  self.assertEqual(self.events,[])
 def test_database_symlink_rejected_and_old_service_recovered(self):
  original=self.data/'db/db.sqlite3';held=self.root/'original';original.rename(held);original.symlink_to(held)
  with self.assertRaises(OSError):self.switch()
  self.assertFalse(self.drop.exists());self.assertEqual(json.loads(self.tx.journal.read_text())['phase'],'rolled_back')
 def test_unknown_database_file_holds_before_stop(self):
  (self.data/'db/new.db').write_bytes(b'')
  with self.assertRaises(ValueError):self.switch()
  self.assertEqual(self.events,[])
 def test_container_storage_is_never_traversed(self):
  storage=self.data/'.local/share/containers';storage.mkdir(parents=True)
  for parent in [storage,storage.parent,storage.parent.parent]:parent.chmod(0o700)
  os.mkfifo(storage/'never-open-this-fifo');(storage/'root-link').symlink_to('/')
  self.switch();j=json.loads(self.tx.journal.read_text());self.assertEqual(j['snapshot']['files'],2)
 def test_unknown_user_storage_holds(self):
  (self.data/'.local/share/new-app').mkdir(parents=True)
  for parent in [self.data/'.local',self.data/'.local/share']:parent.chmod(0o700)
  with self.assertRaises(ValueError):validate_layout(self.data,os.getuid())
 def test_tampered_snapshot_does_not_restart_with_damaged_data(self):
  self.interrupt=True
  with self.assertRaises(KeyboardInterrupt):self.switch()
  j=json.loads(self.tx.journal.read_text());(pathlib.Path(j['backup'])/'data/settings.json').write_text('{}')
  self.events=[]
  with self.assertRaises(ValueError):self.tx.recover()
  self.assertNotIn(['systemctl','start','seerr'],self.events)
 def test_wal_snapshot_is_materialized_and_integrity_checked(self):
  db=sqlite3.connect(self.data/'db/db.sqlite3');db.execute('PRAGMA journal_mode=WAL');db.execute("INSERT INTO evidence VALUES ('wal-retained')");db.commit()
  try:
   target=self.root/'copy';summary=snapshot(self.data,target,os.getuid())
   with sqlite3.connect(target/'db/db.sqlite3') as result:self.assertEqual(result.execute('SELECT COUNT(*) FROM evidence').fetchone()[0],2)
   self.assertTrue(summary['database_quick_check']);self.assertFalse((target/'db/db.sqlite3-wal').exists())
  finally:db.close()
 def test_recovery_idempotent_after_acceptance(self):
  self.switch();before=self.value();self.events=[];self.tx.recover();self.assertEqual(self.value(),before)
  self.assertNotIn(['systemctl','stop','seerr'],self.events)
if __name__=='__main__':unittest.main()
