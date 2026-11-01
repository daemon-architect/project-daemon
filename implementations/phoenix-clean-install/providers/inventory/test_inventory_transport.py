import ast,datetime,importlib.util,ipaddress,json,os,pathlib,subprocess,tempfile,types,unittest
from unittest.mock import patch
import inventory_transport as t
import sys
sys.path.insert(0,str(pathlib.Path(__file__).parent))
import build_reader,service_policy,provision
B=pathlib.Path(__file__).parent
SOURCE=B/'infrastructure_inventory_dedicated.py' if (B/'infrastructure_inventory_dedicated.py').exists() else B.parent.parent/'payload/opt/daemon/phoenix/api/infrastructure_inventory.py'
class InventoryIdentityContracts(unittest.TestCase):
 def inputs(self,root):
  root=pathlib.Path(root);credentials=root/'inventory';credentials.mkdir(mode=0o700);key=credentials/'id_ed25519';key.write_text('fixture-only');key.chmod(0o600);hosts=credentials/'known_hosts';hosts.write_text('fixture-only');hosts.chmod(0o600);cfg={'schema':t.SCHEMA,'node':'forge-01','host':'192.168.80.10','identity_file':str(key),'known_hosts_file':str(hosts)};path=root/'transport.json';path.write_text(json.dumps(cfg));path.chmod(0o600);return path,credentials,cfg
 def test_explicit_identity_has_no_ambient_ssh_configuration_or_remote_shell(self):
  with tempfile.TemporaryDirectory() as root:
   path,keys,cfg=self.inputs(root);loaded=t.load_config(path,os.getuid(),keys,os.getgid());args=t.ssh_argv(loaded);self.assertEqual(args[-1],'root@192.168.80.10');self.assertIn('IdentitiesOnly=yes',args);self.assertIn('StrictHostKeyChecking=yes',args);self.assertIn('ClearAllForwardings=yes',args);self.assertEqual(args[1:3],['-F','/dev/null']);self.assertNotIn('python3 -c',args)
 def test_world_readable_private_key_refused(self):
  with tempfile.TemporaryDirectory() as root:
   path,keys,cfg=self.inputs(root);pathlib.Path(cfg['identity_file']).chmod(0o644)
   with self.assertRaises(ValueError):t.load_config(path,os.getuid(),keys,os.getgid())
 def test_symlink_input_refused(self):
  with tempfile.TemporaryDirectory() as root:
   path,keys,cfg=self.inputs(root);key=pathlib.Path(cfg['identity_file']);key.rename(keys/'real');key.symlink_to(keys/'real')
   with self.assertRaises(ValueError):t.load_config(path,os.getuid(),keys,os.getgid())
 def test_public_management_target_refused(self):
  with self.assertRaises(ValueError):t.private_address('203.0.113.10')
 def test_missing_mapping_has_no_implicit_root_key_fallback(self):
  with tempfile.TemporaryDirectory() as root:
   with self.assertRaises(FileNotFoundError):t.load_config(pathlib.Path(root)/'missing')
 def test_foreign_or_legacy_provider_is_rejected(self):
  cfg={'node':'forge-01'}
  for payload in [{'guests':[],'observed_at':'now'},{'guests':[],'observed_at':'now','provider_node':'different','transport_contract':1},{'guests':[],'observed_at':'now','provider_node':'forge-01','transport_contract':True}]:
   with self.assertRaises(ValueError):t.validate_payload(payload,cfg)
 def test_current_provider_timestamp_is_required(self):
  cfg={'node':'forge-01'};payload={'guests':[],'provider_node':'forge-01','transport_contract':1,'observed_at':datetime.datetime.now(datetime.timezone.utc).isoformat()};self.assertIs(t.validate_payload(payload,cfg),payload);payload['observed_at']=(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(hours=1)).isoformat()
  with self.assertRaises(ValueError):t.validate_payload(payload,cfg)
 def test_loopback_bind_alias_is_not_advertised_as_a_guest_network_address(self):
  tree=ast.parse(SOURCE.read_text());assignment=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(k,ast.Name) and k.id=='PROXMOX_READ_SCRIPT' for k in n.targets));inside=ast.parse(ast.literal_eval(assignment.value));fn=next(n for n in inside.body if isinstance(n,ast.FunctionDef) and n.name=='observe_addresses');ns={'ipaddress':ipaddress,'subprocess':subprocess,'json':json,'inventory_agent_command':lambda g:['fixture']};exec(compile(ast.Module(body=[fn],type_ignores=[]),'address-observer','exec'),ns);g={'status':'running','type':'qemu','config':{}}
  data={'result':[{'name':'lo','ip-addresses':[{'ip-address':'192.168.80.200'}]},{'name':'eth0','ip-addresses':[{'ip-address':'192.168.80.201'}]}]}
  with patch.object(subprocess,'run',return_value=types.SimpleNamespace(stdout=json.dumps(data))):ns['observe_addresses'](g)
  self.assertEqual(g['addresses'],['192.168.80.201'])
 def test_future_inventory_is_stale(self):
  spec=importlib.util.spec_from_file_location('inventory_test_target',SOURCE);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);at=(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(hours=1)).isoformat();self.assertEqual(m.annotate({'guests':[],'observed_at':at})['status'],'stale')
 def test_collection_failure_retains_dedicated_snapshot_without_legacy_access(self):
  spec=importlib.util.spec_from_file_location('inventory_retention_test',SOURCE);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
  with tempfile.TemporaryDirectory() as root:
   root=pathlib.Path(root);m.SNAPSHOT=root/'unavailable-legacy';m.COLLECTOR_SNAPSHOT=root/'current.json';m.COLLECTOR_SNAPSHOT.write_text(json.dumps({'guests':[{'vmid':501}],'observed_at':datetime.datetime.now(datetime.timezone.utc).isoformat()}))
   with patch.object(m,'collect',side_effect=OSError('controlled failure')):result=m.publish()
   self.assertEqual(result['guests'],[{'vmid':501}]);self.assertEqual(result['status'],'stale');self.assertIn('error',result);self.assertFalse(m.SNAPSHOT.exists())
 def test_fixed_reader_exactly_matches_controller_schema(self):
  self.assertEqual(build_reader.assignment(SOURCE,'PROXMOX_READ_SCRIPT'),build_reader.assignment(B/'reader.py','SCRIPT'))
 def test_unconfigured_policy_has_no_allowed_peer(self):
  body=service_policy.dropin();self.assertIn('IPAddressDeny=any',body);self.assertNotIn('IPAddressAllow=192.',body);self.assertEqual([x for x in body.splitlines() if x.startswith('IPAddressAllow=')],['IPAddressAllow='])
 def test_only_private_ipv4_can_become_a_peer_policy(self):
  with self.assertRaises(ValueError):service_policy.dropin('203.0.113.10')
  with self.assertRaises(ValueError):service_policy.dropin('192.168.80.10\nIPAddressAllow=any')
 def test_key_intake_refuses_options_or_multiple_lines(self):
  for value in ['command="sh" ssh-ed25519 fixture','ssh-rsa fixture','ssh-ed25519 fixture\nssh-ed25519 other']:
   with self.assertRaises(ValueError):provision.public_key(value)
if __name__=='__main__':unittest.main()
