import ast,copy,json,pathlib,tempfile,time,unittest
from unittest.mock import patch
import application_acceptance as a
source=pathlib.Path(__file__).with_name('coordinator.py').read_text();tree=ast.parse(source)
class TimingAndPermission(unittest.TestCase):
 def test_window_rejects_early_and_missed_schedule(self):
  ns={'START_AT':100,'LATEST_START':400};node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='execution_window');exec(compile(ast.Module(body=[node],type_ignores=[]),'window','exec'),ns)
  for value,expected in [(99,False),(100,True),(400,True),(401,False)]:self.assertEqual(ns['execution_window'](value),expected)
 def test_permission_accepts_routeros_list_and_string_but_not_negation(self):
  node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='switch_permission')
  for policy,expected in [(['ssh','reboot','read'],True),('ssh,reboot,read',True),(['ssh','!reboot','read'],False),('ssh,!reboot,read',False)]:
   ns={'switch_rows':lambda _,p=policy:[{'name':'daemon-ops','policy':p}]};exec(compile(ast.Module(body=[node],type_ignores=[]),'policy','exec'),ns);self.assertEqual(ns['switch_permission'](),expected)
class Acceptance(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.path=pathlib.Path(self.tmp.name)/'proof.json'
  self.proof={'stage':'FINAL_HOST_REBOOT_SCHEDULED_APPLICATION_ACCEPTANCE_PENDING','observed_at':time.time(),'stages':[{'stage':x} for x in a.REQUIRED_STAGES]};self.write()
  self.cfg={'proof':str(self.path),'forge':'site-target','cluster_probe':'read-only','expected_kernels':{'media':'new-kernel'},'freshness_files':[],'https_checks':{}}
  self.service={'state':'PASS_BOUNDED_SERVICE_ACCEPTANCE','checks':{'media':{'kernel':'new-kernel','ok':True}}}
 def write(self):self.path.write_text(json.dumps(self.proof))
 def run_cycle(self,cluster=True):
  with patch.object(a,'original_cycle',return_value=copy.deepcopy(self.service)),patch.object(a,'remote',return_value={'ok':cluster}):return a.acceptance(self.cfg)
 def test_all_measured_gates_pass(self):self.assertEqual(self.run_cycle()['state'],'PASS_BOUNDED_SERVICE_ACCEPTANCE')
 def test_missing_network_boot_does_not_pass(self):
  self.proof['stages']=[x for x in self.proof['stages'] if x['stage']!='RELAYX_BOOT_VERIFIED'];self.write();self.assertNotEqual(self.run_cycle()['state'],'PASS_BOUNDED_SERVICE_ACCEPTANCE')
 def test_historical_or_future_proof_does_not_pass(self):
  for stamp in [time.time()-5*3600,time.time()+3600]:
   self.proof['observed_at']=stamp;self.write();self.assertNotEqual(self.run_cycle()['state'],'PASS_BOUNDED_SERVICE_ACCEPTANCE')
 def test_abort_or_intermediate_proof_does_not_pass(self):
  self.proof['stage']='REBOOT_ABORTED_CONSUMERS_RESTORED';self.write();self.assertNotEqual(self.run_cycle()['state'],'PASS_BOUNDED_SERVICE_ACCEPTANCE')
 def test_cluster_failure_does_not_pass(self):self.assertNotEqual(self.run_cycle(False)['state'],'PASS_BOUNDED_SERVICE_ACCEPTANCE')
 def test_old_kernel_does_not_pass(self):
  self.service['checks']['media']['kernel']='old-kernel';self.assertNotEqual(self.run_cycle()['state'],'PASS_BOUNDED_SERVICE_ACCEPTANCE')
 def test_application_failure_does_not_pass(self):
  self.service['state']='WAITING_FOR_SERVICE_READINESS';self.assertNotEqual(self.run_cycle()['state'],'PASS_BOUNDED_SERVICE_ACCEPTANCE')
 def test_unavailable_telemetry_does_not_pass(self):
  self.cfg['freshness_files']=['absent-test-evidence.json'];self.assertNotEqual(self.run_cycle()['state'],'PASS_BOUNDED_SERVICE_ACCEPTANCE')
 def test_untrusted_https_does_not_pass(self):
  self.cfg['https_checks']={'site':'https://site.invalid/'}
  with patch.object(a.urllib.request,'urlopen',side_effect=RuntimeError('untrusted')):self.assertNotEqual(self.run_cycle()['state'],'PASS_BOUNDED_SERVICE_ACCEPTANCE')
if __name__=='__main__':unittest.main()
class RestrictedProbe(unittest.TestCase):
 def test_registered_service_states_pass(self):
  self.assertTrue(a.fixed_result({'available':True,'observed_at':100,'service_count':3,'issues':[]},['manager','indexer','dashboard'],101)['ok'])
 def test_unavailable_stale_or_incomplete_probe_fails(self):
  for value in [{'available':False,'observed_at':100,'service_count':3,'issues':[]},{'available':True,'observed_at':0,'service_count':3,'issues':[]},{'available':True,'observed_at':100,'service_count':2,'issues':[]}]:self.assertFalse(a.fixed_result(value,['manager','indexer','dashboard'],200)['ok'])
 def test_failed_registered_service_fails(self):
  self.assertFalse(a.fixed_result({'available':True,'observed_at':100,'service_count':3,'issues':[{'kind':'service','unit':'indexer'}]},['manager','indexer','dashboard'],101)['ok'])
class StorageDependencyClassification(unittest.TestCase):
 def probe(self,config,vmid=532):
  import contextlib,io,subprocess
  body=next(n.value for n in ast.walk(tree) if isinstance(n,ast.Constant) and isinstance(n.value,str) and 'local_boot_unlocked_autostart' in n.value and n.value.startswith('import subprocess'))
  def fake(args,**kwargs):
   if args==['hostname','-s']:return 'forge-01\n'
   if '/cluster/resources' in args:return json.dumps([{'node':'forge-01','vmid':vmid,'status':'running'}])
   return json.dumps(config)
  output=io.StringIO()
  with patch.object(subprocess,'check_output',side_effect=fake),contextlib.redirect_stdout(output):exec(body,{})
  return json.loads(output.getvalue())['local_boot_unlocked_autostart']
 def test_local_disk_and_known_media_filesystem_pass(self):self.assertTrue(self.probe({'onboot':1,'scsi0':'local-lvm:vm-532-disk-0','virtiofs0':'dirid=staging'}))
 def test_shared_virtio_disk_fails(self):self.assertFalse(self.probe({'onboot':1,'virtio0':'shared-nas:disk'}))
 def test_new_filesystem_consumer_fails(self):self.assertFalse(self.probe({'onboot':1,'virtiofs0':'dirid=staging'},vmid=523))
