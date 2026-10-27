import ast,pathlib,unittest
# Load only pure parser; importing the coordinator requires protected operational transports.
s=pathlib.Path(__file__).with_name('coordinator.py').read_text();tree=ast.parse(s)
node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='uptime_seconds');ns={};exec(compile(ast.Module(body=[node],type_ignores=[]),'parser','exec'),ns)
class Tests(unittest.TestCase):
 def test_observed_format(self):self.assertEqual(ns['uptime_seconds']('1w5d06:28:19'),1060099)
 def test_new_boot(self):self.assertEqual(ns['uptime_seconds']('00:01:30'),90)
 def test_duration_format(self):self.assertEqual(ns['uptime_seconds']('1m30s'),90)
 def test_invalid(self):
  for x in ['', 'unknown', '00:90:00']:
   with self.assertRaises(ValueError):ns['uptime_seconds'](x)
 def test_scope_and_no_force(self):
  self.assertIn('assert switch_permission()',s)
  self.assertIn("assert set(v['running'])==(EXPECTED if h=='forge' else set())",s)
  self.assertNotIn("['qm','stop'",s)
def workflow_module():
 import types,os,sys,time,json
 # Compile only function definitions into fake transport globals: tests cannot reach the lab.
 m=types.ModuleType('isolated_coordinator')
 m.__dict__.update(pathlib=pathlib,os=os,sys=types.SimpleNamespace(argv=['test']),time=time,json=json,
  B=pathlib.Path('/unused'),REMOTE='/unused',EXPECTED={1},START_AT=0,LATEST_START=float('inf'),
  t=types.SimpleNamespace(host=lambda *a,**k:None,cerberus=lambda *a,**k:None),
  switch=types.SimpleNamespace(call=lambda *a,**k:None),
  nas=types.SimpleNamespace(a=types.SimpleNamespace(PRE=''),LOG_PREP='log',FORGE_PREP='forge',FORGE_RESUME='forge-resume',LOG_RESUME='log-resume',nas=lambda *a,**k:None),
  F2_PREP='forge02',F2_RESUME='forge02-resume',CERB='firewall')
 funcs=[n for n in tree.body if isinstance(n,ast.FunctionDef)]
 exec(compile(ast.Module(body=funcs,type_ignores=[]),'coordinator','exec'),m.__dict__)
 return m
class WorkflowTests(unittest.TestCase):
 def test_denied_preflight_has_no_started_marker_or_transport_actions(self):
  import tempfile
  from unittest.mock import patch
  m=workflow_module()
  with tempfile.TemporaryDirectory() as d,patch.object(m,'B',pathlib.Path(d)),patch.object(m,'preflight',side_effect=AssertionError('blocked')),patch.object(m.t,'host') as remote,patch.object(m.t,'cerberus') as firewall,patch.object(m.switch,'call') as switch:
   with self.assertRaises(AssertionError):m.main()
   self.assertFalse((pathlib.Path(d)/'started').exists());remote.assert_not_called();firewall.assert_not_called();switch.assert_not_called()
 def test_successful_sequence_reboots_network_then_storage_then_compute(self):
  import tempfile
  from unittest.mock import patch
  m=workflow_module();stages=[]
  health={'pools_online':True,'locked_count':0,'jobs':[],'boot_id':'before'}
  cluster={'tasks_empty':True,'three_votes':True,'quorate':True,'running':[],'boot_id':'before'}
  with tempfile.TemporaryDirectory() as d,patch.object(m,'B',pathlib.Path(d)),patch.object(m,'preflight',return_value=True),patch.object(m,'save',side_effect=lambda stage,**kw:stages.append(stage)),patch.object(m,'quiesce_schedules'),patch.object(m,'observe_handoff'),patch.object(m,'wait',return_value=True),patch.object(m,'nas_health',return_value=health),patch.object(m,'cluster',return_value=cluster),patch.object(m.t,'host',return_value={}),patch.object(m.t,'cerberus',return_value={'boot':'before','wireguard_interfaces':5}),patch.object(m.switch,'call',return_value='1w00:00:00'),patch.object(m.nas,'nas',return_value={}),patch.object(m.time,'sleep'):
   m.main()
  requests=[x for x in stages if x.endswith('_REBOOT_REQUESTED')]
  self.assertEqual(requests,['CERBERUS_REBOOT_REQUESTED','RELAYX_REBOOT_REQUESTED','ARRAKIS_REBOOT_REQUESTED','CALADAN_REBOOT_REQUESTED','FORGE02_REBOOT_REQUESTED'])
  self.assertLess(stages.index('STORAGE_CONSUMERS_RESTORED'),stages.index('FORGE02_REBOOT_REQUESTED'))
  self.assertEqual(stages[-1],'FINAL_HOST_REBOOT_SCHEDULED_APPLICATION_ACCEPTANCE_PENDING')
if __name__=='__main__':unittest.main()
