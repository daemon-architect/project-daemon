import contextlib,hashlib,json,pathlib,tempfile,time,unittest
from unittest.mock import patch
import environment_maintenance as m
class Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.base=pathlib.Path(self.tmp.name);(self.base/'plan.json').write_text(json.dumps({'start_at':time.time()-1,'kernel_source_sha256':'fixture','coordinator_sha256':hashlib.sha256(pathlib.Path(m.__file__).read_bytes()).hexdigest(),'transport_sha256':hashlib.sha256(pathlib.Path(m.__file__).with_name('transport.py').read_bytes()).hexdigest()}));self.events=[];self.flags={'firewall':0,'switch':0,'arrakis':0,'caladan':0,'quiesced':False,'mounts':False}
  for name,value in [('B',self.base),('save',lambda stage,**values:self.events.append(stage)),('preflight',lambda cfg:True),('nas_health',self.nas_health),('wait',self.wait)]:
   p=patch.object(m,name,value);p.start();self.addCleanup(p.stop)
  for parent,name,value in [(m.t,'host',self.host),(m.t,'cerberus',self.cerberus),(m.switch,'call',self.switch),(m.nas,'nas',self.nas)]:
   p=patch.object(parent,name,value);p.start();self.addCleanup(p.stop)
 def host(self,host,code,data=None,timeout=60):
  if code==m.QUIESCE:self.flags['quiesced']=True;self.assertEqual(set(data['stop_order']),m.EXPECTED-m.KEEP);return {'quiesced':True}
  if code==m.MOUNTS:self.flags['mounts']=True;return {'mounts_verified':4}
  if code==m.HANDOFF:
   self.assertTrue(self.flags['mounts']);self.assertEqual(set(data['proof']),{'cerberus','relayx','arrakis','caladan'});self.assertTrue(all(data['proof'].values()));return {'scheduled':True,'native_verifier_enabled':True}
  if code==m.ABORT:return {'restore_failure_count':0}
  return {'ok':True}
 def cerberus(self,code):
  if code!=m.CERB:self.assertTrue(self.flags['quiesced']);self.flags['firewall']+=1;return {'requested':True}
  return {'boot':str(self.flags['firewall']),'dns_running':True,'filter_enabled':True,'wireguard_available':True,'wireguard_interfaces':5,'update_running':False}
 def switch(self,code):
  if 'reboot' in code:self.assertTrue(self.flags['quiesced']);self.flags['switch']+=1;return ''
  return '00:00:20' if self.flags['switch'] else '2d00:00:00'
 def nas_health(self,name):return {'boot_id':str(self.flags[name]),'pools_online':True,'locked_count':0,'automatic_unlock_ready':True,'critical_job_count':0,'resilver_active':False}
 def nas(self,name,code,timeout=60):self.assertTrue(self.flags['quiesced']);self.flags[name]+=1;return {'requested':True}
 def wait(self,check,seconds=900):
  value=check()
  if not value:raise RuntimeError('fixture_deadline')
  return value
 def test_success_orders_quiesce_network_storage_and_single_handoff(self):
  m.main();self.assertEqual(self.flags['firewall'],1);self.assertEqual(self.flags['switch'],1);self.assertEqual(self.flags['arrakis'],1);self.assertEqual(self.flags['caladan'],1);self.assertEqual(self.events[-1],'FINAL_HOST_REBOOT_SCHEDULED_APPLICATION_ACCEPTANCE_PENDING');self.assertTrue((self.base/'started').exists());self.assertLess(self.events.index('CONSUMERS_QUIESCED'),self.events.index('CERBERUS_REBOOT_REQUESTED'));self.assertLess(self.events.index('CALADAN_BOOT_VERIFIED'),self.events.index('STORAGE_MOUNTS_VERIFIED'))
 def test_outside_window_never_begins(self):
  (self.base/'plan.json').write_text(json.dumps({'start_at':time.time()+600,'coordinator_sha256':hashlib.sha256(pathlib.Path(m.__file__).read_bytes()).hexdigest(),'transport_sha256':hashlib.sha256(pathlib.Path(m.__file__).with_name('transport.py').read_bytes()).hexdigest()}))
  with self.assertRaises(AssertionError):m.main()
  self.assertFalse((self.base/'started').exists());self.assertFalse(self.events)
 def test_cannot_replay_existing_attempt(self):
  (self.base/'started').touch()
  with self.assertRaises(AssertionError):m.main()
  self.assertFalse(self.events)
 def test_incomplete_network_boot_aborts_before_storage_reboot(self):
  with patch.object(m,'wait',side_effect=RuntimeError('fixture_deadline')):
   with self.assertRaises(SystemExit):m.main()
  self.assertEqual(self.flags['arrakis'],0);self.assertNotIn('FINAL_HOST_REBOOT_SCHEDULED_APPLICATION_ACCEPTANCE_PENDING',self.events);self.assertIn('ABORTED_CONSUMERS_RESTORED',self.events)
 def test_guest_quiesce_failure_never_reboots_network(self):
  real=self.host
  def fail(host,code,data=None,timeout=60):
   if code==m.QUIESCE:raise RuntimeError('fixture_shutdown')
   return real(host,code,data,timeout)
  with patch.object(m.t,'host',fail):
   with self.assertRaises(SystemExit):m.main()
  self.assertEqual(self.flags['firewall'],0);self.assertEqual(self.flags['switch'],0)
 def test_switch_unchanged_boot_cannot_pass_from_a_different_uptime_string(self):
  def call(code):
   if 'reboot' in code:self.flags['switch']+=1;return ''
   return '00:00:20' if self.flags['switch'] else '00:00:05'
  with patch.object(m.switch,'call',call):
   with self.assertRaises(SystemExit):m.main()
  self.assertEqual(self.flags['arrakis'],0);self.assertNotIn('RELAYX_BOOT_VERIFIED',self.events)
 def test_resilver_and_locked_pool_are_not_ready(self):
  value=self.nas_health('arrakis');value['resilver_active']=True;self.assertFalse(m.healthy_nas(value));value['resilver_active']=False;value['locked_count']=1;self.assertFalse(m.healthy_nas(value))
 def test_uptime_parsing_and_malformed_rejection(self):
  self.assertEqual(m.uptime_seconds('2d00:00:01'),172801);self.assertEqual(m.uptime_seconds('1h2m3s'),3723)
  for value in ['', 'bad', '00:99:00']:
   with self.assertRaises(ValueError):m.uptime_seconds(value)
 def test_manual_firmware_update_finishes_before_reboot(self):
  cfg=json.loads((self.base/'plan.json').read_text());cfg['firmware_update']=True;(self.base/'plan.json').write_text(json.dumps(cfg));updated=[False];original=self.cerberus
  def native(code):
   if 'firmware update' in code:updated[0]=True;return {'requested':True}
   if code==m.CERB:return {'boot':str(self.flags['firewall']),'dns_running':True,'filter_enabled':True,'wireguard_available':True,'wireguard_interfaces':5,'update_running':False,'firmware_worker_active':False,'package_version':'26.7.8_2' if updated[0] else '26.7.6_3'}
   return original(code)
  with patch.object(m.t,'cerberus',native):m.main()
  self.assertTrue(updated[0]);self.assertLess(self.events.index('CERBERUS_STABLE_UPDATE_INSTALLED'),self.events.index('CERBERUS_REBOOT_REQUESTED'));self.assertEqual(self.flags['firewall'],1)
 def test_failed_firmware_request_cannot_reboot_storage(self):
  cfg=json.loads((self.base/'plan.json').read_text());cfg['firmware_update']=True;(self.base/'plan.json').write_text(json.dumps(cfg));original=self.cerberus
  def native(code):return {'requested':False} if 'firmware update' in code else original(code)
  with patch.object(m.t,'cerberus',native):
   with self.assertRaises(SystemExit):m.main()
  self.assertEqual(self.flags['arrakis'],0);self.assertIn('ABORTED_CONSUMERS_RESTORED',self.events)
if __name__=='__main__':unittest.main()
