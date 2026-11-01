import json,unittest
from unittest.mock import patch
import enterprise_restore as r
class RestoreContracts(unittest.TestCase):
 def setUp(self):
  self.automation=patch.object(r,"automation_health",return_value={"healthy":True});self.automation.start();self.addCleanup(self.automation.stop)
 def test_hardware_and_executable_mappings_rejected(self):
  for key in ['hostpci0','usb0','virtiofs0','args','hookscript']:
   with self.assertRaises(r.Refused):r.validate_backup_settings(key+': fixture')
 def test_secret_notes_are_not_returned_in_public_status(self):
  cfg={'profiles':[{'id':'log','name':'LOG'}]};history={'log':{'state':'verified','cleanup':'temporary_vm_removed','verified_at':r.time.time(),'backup':'not-public','task':'not-public','checks':[]}}
  with patch.object(r,'read',side_effect=[history,{},{}]):value=r.status(cfg)
  self.assertNotIn('not-public',json.dumps(value));self.assertTrue(value['profiles'][0]['current'])
 def test_missing_receipt_is_not_healthy(self):
  with patch.object(r,'read',return_value={}):self.assertEqual(r.status({'profiles':[{'id':'log','name':'LOG'}]})['state'],'attention')
 def test_cleanup_required_before_success_display(self):
  with patch.object(r,'read',side_effect=[{'log':{'state':'verified','verified_at':r.time.time(),'cleanup':'needs_review'}},{},{}]):self.assertFalse(r.status({'profiles':[{'id':'log','name':'LOG'}]})['profiles'][0]['current'])
 def test_old_result_does_not_pass_coverage(self):
  with patch.object(r,'read',side_effect=[{'log':{'state':'verified','verified_at':r.time.time()-36*86400,'cleanup':'temporary_vm_removed'}},{},{}]):self.assertFalse(r.status({'profiles':[{'id':'log','name':'LOG'}]})['profiles'][0]['current'])
 def test_ownership_requires_exact_run_and_name(self):
  report={'test_name':'VERIFY-LOG','run_id':'owned'};self.assertTrue(r.owned({'name':'VERIFY-LOG','description':'enterprise-restore-assurance:owned'},report));self.assertFalse(r.owned({'name':'VERIFY-LOG','description':'enterprise-restore-assurance:other'},report))
 def test_link_down_is_not_accepted_as_final_isolation(self):self.assertFalse(r.isolation({'onboot':0,'net0':'virtio,link_down=1'}))
 def test_no_nic_and_onboot_off_required(self):
  self.assertTrue(r.isolation({'onboot':0}));self.assertFalse(r.isolation({'onboot':1}));self.assertFalse(r.isolation({'onboot':0,'hostpci0':'fixture'}))
 def test_every_attached_and_unused_disk_must_belong_to_test_copy(self):
  cfg={'restore_storage':'local-lvm','test_vmid':9910};good={'scsi0':'local-lvm:vm-9910-disk-0,size=32G','efidisk0':'local-lvm:vm-9910-disk-1','ide2':'none,media=cdrom'};self.assertTrue(r.owned_disks(good,cfg))
  for key,value in [('unused0','local-lvm:vm-523-disk-0'),('scsi1','local-lvm:vm-99100-disk-0'),('ide2','local-lvm:vm-523-cloudinit,media=cdrom')]:self.assertFalse(r.owned_disks({**good,key:value},cfg))
 def test_snapshot_sections_are_not_source_settings(self):self.assertEqual(r.validate_backup_settings('net0: fixture\n[snapshot]\nhookscript: ignored'),{'net0':'fixture'})
 def test_dst_window_is_unambiguous(self):
  from datetime import datetime
  from zoneinfo import ZoneInfo
  now=datetime(2026,11,1,1,0,tzinfo=ZoneInfo('America/New_York')).timestamp();due=r.next_maintenance(now);self.assertEqual(datetime.fromtimestamp(due,ZoneInfo('America/New_York')).hour,4);self.assertEqual(due-now,4*3600)
 def test_cleanup_never_contains_force_stop(self):
  import inspect
  source=inspect.getsource(r.cleanup);self.assertNotIn("'stop'",source);self.assertNotIn('--forceStop',source);self.assertNotIn('--skiplock',source)
 def test_all_guest_probes_are_valid_python(self):
  for profile in ['ctrl','log','mon','wazuh']:compile(r.guest_script(profile,'test-marker'),'probe','exec')
class WazuhReadinessContracts(unittest.TestCase):
 def evaluate(self,missing=None):
  import contextlib,io,socket,types
  required=['wazuh-modulesd','wazuh-monitord','wazuh-logcollector','wazuh-remoted','wazuh-syscheckd','wazuh-analysisd','wazuh-execd','wazuh-db','wazuh-apid'];output='\n'.join(x+' is running...' for x in required if x!=missing)+'\nwazuh-clusterd not running...'
  def command(argv,**kwargs):return types.SimpleNamespace(returncode=1,stdout=output) if argv[0]=='/var/ossec/bin/wazuh-control' else types.SimpleNamespace(returncode=0,stdout='active')
  stream=io.StringIO()
  with patch.object(r.subprocess,'run',side_effect=command),patch.object(socket,'create_connection'),contextlib.redirect_stdout(stream):exec(compile(r.guest_script('wazuh','test-marker'),'restored-wazuh-probe','exec'),{})
  return json.loads(stream.getvalue())
 def test_disabled_optional_daemon_exit_one_does_not_fail_required_readiness(self):self.assertTrue(self.evaluate()['passed'])
 def test_missing_required_analysis_process_still_fails(self):self.assertFalse(self.evaluate('wazuh-analysisd')['passed'])
class AutomationContracts(unittest.TestCase):
 def test_disabled_execution_requires_explicit_serial_transport(self):
  info={'supported_commands':[{'name':'guest-ping','enabled':True},{'name':'guest-exec','enabled':False},{'name':'guest-exec-status','enabled':False}]}
  self.assertTrue(r.transport_capable(info,'serial'));self.assertFalse(r.transport_capable(info,'qga'))
 def test_missing_or_unknown_transport_cannot_pass_preflight(self):
  self.assertFalse(r.transport_capable({},'qga'));self.assertFalse(r.transport_capable({},'serial'));self.assertFalse(r.transport_capable({'supported_commands':[{'name':'guest-ping','enabled':True}]},'unknown'))
 def test_admission_refuses_without_independent_guard_before_any_restore(self):
  cfg={'test_vmid':9910,'profiles':[{'id':'log','source_vmid':521}]}
  with patch.object(r,'next_maintenance',return_value=r.time.time()+4*3600),patch.object(r,'cmd',return_value='active'),patch.object(r,'automation_health',return_value={'guard_recent':False,'expiry_guard':{}}):
   with self.assertRaisesRegex(r.Refused,'Independent expiry guard'):r.run(cfg,'log')
 def test_disabled_rotation_never_reports_healthy(self):
  good={'enabled':True,'active':True,'future_deadline':True}
  with patch.object(r,'timer_contract',side_effect=[{**good,'enabled':False},good]),patch.object(r,'read',return_value={'observed_at':1000,'cleanup_attention':False}):self.assertFalse(r.automation_health(1000)['healthy'])
 def test_stale_or_future_guard_cannot_pass(self):
  good={'enabled':True,'active':True,'future_deadline':True}
  for observed in [0,1001]:
   with patch.object(r,'timer_contract',return_value=good),patch.object(r,'read',return_value={'observed_at':observed,'cleanup_attention':False}):self.assertFalse(r.automation_health(1000)['healthy'])
 def test_elapsed_timer_cannot_pass_even_when_enabled(self):
  good={'enabled':True,'active':True,'future_deadline':False}
  with patch.object(r,'timer_contract',return_value=good),patch.object(r,'read',return_value={'observed_at':1000,'cleanup_attention':False}):self.assertFalse(r.automation_health(1000)['healthy'])
 def test_cleanup_attention_blocks_automation_health(self):
  good={'enabled':True,'active':True,'future_deadline':True}
  with patch.object(r,'timer_contract',return_value=good),patch.object(r,'read',return_value={'observed_at':1000,'cleanup_attention':True}):self.assertFalse(r.automation_health(1000)['healthy'])
if __name__=='__main__':unittest.main()
