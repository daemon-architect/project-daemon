import importlib.util,pathlib,tempfile,unittest
from unittest.mock import patch
P=pathlib.Path(__file__).parent;spec=importlib.util.spec_from_file_location('restore_controller_upgrade',P/'upgrade_controller.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class UpgradeGuards(unittest.TestCase):
 def test_foreign_write_target_refused_before_service_actions(self):
  with patch.object(m.os,'geteuid',return_value=0),patch.object(m,'active') as active:
   with self.assertRaises(AssertionError):m.run({'files':{'foreign':{}}})
   active.assert_not_called()
 def test_nonroot_upgrade_refused_before_service_actions(self):
  with patch.object(m.os,'geteuid',return_value=1000),patch.object(m,'active') as active:
   with self.assertRaises(AssertionError):m.run({'files':{n:{} for n in m.TARGETS}})
   active.assert_not_called()
 def test_atomic_source_replacement_preserves_existing_mode_and_owner(self):
  with tempfile.TemporaryDirectory() as root:
   p=pathlib.Path(root)/'source.py';p.write_text('before');p.chmod(0o640);before=p.stat();m.replace(p,b'after',before);self.assertEqual(p.read_bytes(),b'after');self.assertEqual((p.stat().st_uid,p.stat().st_gid,p.stat().st_mode),(before.st_uid,before.st_gid,before.st_mode));self.assertEqual(sorted(x.name for x in pathlib.Path(root).iterdir()),['source.py'])
 def test_api_socket_startup_is_waited_for_without_a_restart_loop(self):
  import io,types
  class Response(io.BytesIO):
   status=200
  with patch.object(m.urllib.request,'urlopen',side_effect=[OSError('Starting'),Response(b'{"authenticated":false}')]),patch.object(m.time,'monotonic',side_effect=[0,0]),patch.object(m.time,'sleep') as sleep:
   m.wait_api(None);sleep.assert_called_once_with(.25)
 def test_api_readiness_stops_at_its_deadline(self):
  with patch.object(m.urllib.request,'urlopen',side_effect=OSError('Unavailable')),patch.object(m.time,'monotonic',side_effect=[0,16]),patch.object(m.time,'sleep') as sleep:
   with self.assertRaises(OSError):m.wait_api(None)
   sleep.assert_not_called()
 def test_reader_drift_during_observation_is_not_checkpointed_or_overwritten(self):
  import hashlib,types
  from unittest.mock import Mock
  spec=importlib.util.spec_from_file_location('restore_reader_upgrade',P/'upgrade_reader.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
  with tempfile.TemporaryDirectory() as root:
   path=pathlib.Path(root)/'reader.py';path.write_text('before=1\n');target=Mock(wraps=path);target.stat.return_value=types.SimpleNamespace(st_uid=0,st_mode=0o100644)
   cohort={'guests':[{'vmid':523}],'restore_assurance':{'available':True,'state':'healthy','profiles':[{'id':'ctrl','current':True,'identity_recovery':{'checks':{str(n):True for n in range(7)}}},{'id':'log'},{'id':'wazuh'},{'id':'mon'}]}}
   def observe(source):
    if source=='after=1\n':path.write_text('another_admin=1\n')
    return cohort
   with patch.object(reader.os,'geteuid',return_value=0),patch.object(reader,'TARGET',target),patch.object(reader,'observe',side_effect=observe),patch.object(reader.shutil,'copy2') as copy:
    with self.assertRaisesRegex(AssertionError,'changed during preflight'):reader.install('after=1\n',hashlib.sha256(b'before=1\n').hexdigest(),hashlib.sha256(b'after=1\n').hexdigest())
    copy.assert_not_called();self.assertEqual(path.read_text(),'another_admin=1\n')
if __name__=='__main__':unittest.main()
