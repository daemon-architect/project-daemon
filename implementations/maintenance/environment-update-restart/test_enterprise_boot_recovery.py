import hashlib,json,pathlib,tempfile,unittest
from types import SimpleNamespace
from unittest.mock import patch,Mock
import enterprise_boot_recovery as r

class Decisions(unittest.TestCase):
 def call(self,**kw):
  v=dict(running=False,onboot=True,identity_ok=True,maintenance=False,quorate=True,boot_busy=False,audit_ok=True,admin_stopped=False,seen_running=False,locked=False,failed_at=[],now=1000000);v.update(kw);return r.decision(**v)
 def test_delayed_boot_remains_eligible_without_uptime_cutoff(self):self.assertEqual(self.call(now=1800000000),'eligible')
 def test_no_quorum_waits_without_lowering_votes(self):self.assertEqual(self.call(quorate=False),'waiting_for_quorum')
 def test_operator_stop_is_preserved(self):self.assertEqual(self.call(admin_stopped=True),'administrative_stop')
 def test_prior_running_guest_is_not_restarted(self):self.assertEqual(self.call(seen_running=True),'stopped_after_running')
 def test_explicit_maintenance_holds(self):self.assertEqual(self.call(maintenance=True),'maintenance_hold')
 def test_disabled_autostart_is_preserved(self):self.assertEqual(self.call(onboot=False),'autostart_disabled')
 def test_unverified_admin_history_holds(self):self.assertEqual(self.call(audit_ok=False),'administrative_history_unavailable')
 def test_lock_is_not_cleared(self):self.assertEqual(self.call(locked=True),'guest_locked')
 def test_native_boot_has_priority(self):self.assertEqual(self.call(boot_busy=True),'native_startup_in_progress')
 def test_failed_starts_have_cooldown(self):self.assertEqual(self.call(failed_at=[999999]),'retry_cooldown')
 def test_only_recent_failures_count(self):self.assertEqual(self.call(failed_at=[1,2,3]),'eligible')
 def test_failed_start_budget_holds(self):self.assertEqual(self.call(failed_at=[999000,998000,997000]),'retry_limit')
 def test_name_or_storage_change_is_visible_even_if_running(self):self.assertEqual(self.call(running=True,identity_ok=False),'configuration_changed')
 def test_running_guest_has_no_start_action(self):self.assertEqual(self.call(running=True),'running')
 def test_range_and_templates_not_in_allowlist(self):self.assertFalse(r.ALLOWED & {103,500,526,527,528,600,610,620,680,681,682,700,701,702,703})

class NativeFlow(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.base=pathlib.Path(self.tmp.name)/'state';self.now=1800000000.;self.power='stopped';self.calls=[];self.guard=True;self.fail=False;self.admin=set();self.identity=True
  self.row={'vmid':529,'name':'PLEX-01','up_seconds':0};self.patchers=[patch.object(r,'BASE',self.base),patch.object(r,'PAUSE',self.root_pause if hasattr(self,'root_pause') else pathlib.Path(self.tmp.name)/'maintenance.pause'),patch.object(r.os,'geteuid',return_value=0),patch.object(r,'verified_policy',return_value={'guests':[self.row]}),patch.object(r,'guest_configuration',side_effect=lambda row:{'identity_ok':self.identity,'onboot':True,'locked':False}),patch.object(r,'properties',return_value='active'),patch.object(r,'administrative_stops',side_effect=lambda:self.admin),patch.object(r,'storage_ready',side_effect=lambda row:(self.guard,'ready' if self.guard else 'waiting_for_storage')),patch.object(r,'run',side_effect=self.command),patch.object(r.time,'time',side_effect=lambda:self.now),patch.object(r.time,'sleep',return_value=None)]
  for p in self.patchers:p.start()
 def tearDown(self):
  for p in reversed(self.patchers):p.stop()
  self.tmp.cleanup()
 def command(self,args,timeout=30):
  self.calls.append(args)
  if args[:2]==['pvesh','get']:return SimpleNamespace(returncode=0,stdout=json.dumps([{'node':'forge-01','vmid':529,'status':self.power}]))
  if args[:2]==['pvecm','status']:return SimpleNamespace(returncode=0,stdout='Quorate: Yes\n')
  if args[:2]==['qm','start']:
   if not self.fail:self.power='running'
   return SimpleNamespace(returncode=1 if self.fail else 0,stdout='')
  if args[:2]==['qm','status']:return SimpleNamespace(returncode=0,stdout='status: '+self.power+'\n')
  raise AssertionError('Unexpected operation '+str(args[:2]))
 def run_cycle(self):r.main();return json.loads((self.base/'current.json').read_text())
 def starts(self):return [x for x in self.calls if x[:2]==['qm','start']]
 def test_missing_storage_waits_without_spending_start_budget(self):
  self.guard=False;v=self.run_cycle();self.assertEqual(v['checks'][0]['state'],'waiting_for_storage');self.assertEqual(self.starts(),[]);self.assertEqual(json.loads((self.base/'private/state.json').read_text())['failed_starts'],{})
 def test_late_storage_return_recovers_once(self):
  self.guard=False;self.run_cycle();self.now+=7200;self.guard=True;v=self.run_cycle();self.assertEqual(v['checks'][0]['state'],'recovered');self.assertEqual(len(self.starts()),1);self.run_cycle();self.assertEqual(len(self.starts()),1)
 def test_administrative_stop_never_starts(self):
  self.admin={529};v=self.run_cycle();self.assertEqual(v['checks'][0]['state'],'administrative_stop');self.assertEqual(self.starts(),[])
 def test_successful_guest_is_not_restarted_after_later_stop(self):
  self.run_cycle();self.power='stopped';self.now+=61;v=self.run_cycle();self.assertEqual(v['checks'][0]['state'],'stopped_after_running');self.assertEqual(len(self.starts()),1)
 def test_unknown_power_state_is_not_treated_as_stopped(self):
  self.power='unknown';v=self.run_cycle();self.assertEqual(v['checks'][0]['state'],'power_state_unavailable');self.assertEqual(self.starts(),[])
 def test_start_failure_records_budget_and_waits(self):
  self.fail=True;v=self.run_cycle();self.assertEqual(v['checks'][0]['state'],'start_failed');self.now+=60;v=self.run_cycle();self.assertEqual(v['checks'][0]['state'],'retry_cooldown');self.assertEqual(len(self.starts()),1)
 def test_configuration_change_does_not_start(self):
  self.identity=False;v=self.run_cycle();self.assertEqual(v['checks'][0]['state'],'configuration_changed');self.assertEqual(self.starts(),[])
 def test_no_reboot_shutdown_unlock_or_quorum_override(self):
  self.run_cycle();self.assertTrue(all(a[:2] in [['pvesh','get'],['pvecm','status'],['qm','start'],['qm','status']] for a in self.calls))
 def test_only_completed_cycle_replaces_public_receipt(self):
  writes=[];original=r.atomic
  def record(path,value,mode=0o600):
   if path==self.base/'current.json':writes.append(json.loads(json.dumps(value)))
   return original(path,value,mode)
  with patch.object(r,'atomic',side_effect=record):self.run_cycle()
  self.assertEqual(len(writes),1);self.assertNotEqual(writes[0]['state'],'checking');self.assertEqual(len(writes[0]['checks']),1)
  self.assertTrue((self.base/'private/progress.json').exists())
 def test_missing_audit_holds_and_is_visible(self):
  self.admin=None;v=self.run_cycle();self.assertEqual(v['state'],'attention');self.assertEqual(v['checks'][0]['state'],'administrative_history_unavailable');self.assertEqual(self.starts(),[])

class GuardIntegrity(unittest.TestCase):
 def test_changed_guard_never_runs_or_unlocks(self):
  p=Mock();p.stat.return_value=SimpleNamespace(st_uid=0,st_mode=0o600);p.read_bytes.return_value=b'changed'
  with patch.object(r.pathlib,'Path',return_value=p),patch.object(r,'run') as run:
   self.assertEqual(r.storage_ready({'vmid':529,'guard_path':'/var/lib/vz/snippets/plex-r10-media-guard.py','guard_sha256':hashlib.sha256(b'approved').hexdigest()}),(False,'guard_changed'));run.assert_not_called()

if __name__=='__main__':unittest.main()
