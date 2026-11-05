import copy,importlib.util,pathlib,types,unittest,unittest.mock as mock
spec=importlib.util.spec_from_file_location('protection',pathlib.Path(__file__).with_name('protect_config.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
PROFILE={'sha256':{p:'a'*64 for p in m.FILES}}
class ProtectionTests(unittest.TestCase):
 def test_exact_scope(self):self.assertEqual(len(m.plan(PROFILE)),12)
 def test_extra_path(self):
  p=copy.deepcopy(PROFILE);p['sha256']['/etc/shadow']='b'*64
  with self.assertRaises(m.Stop):m.plan(p)
 def test_missing_path(self):
  p=copy.deepcopy(PROFILE);del p['sha256'][m.FILES[0]]
  with self.assertRaises(m.Stop):m.plan(p)
 def test_invalid_hash(self):
  p=copy.deepcopy(PROFILE);p['sha256'][m.FILES[0]]='not reviewed'
  with self.assertRaises(m.Stop):m.plan(p)
 def test_no_apply_does_not_mutate(self):
  desired=m.plan(PROFILE);old=[{**r,'dev':1,'ino':i,'uid':1000 if i<3 else 0} for i,r in enumerate(desired)]
  with mock.patch.object(m,'snapshot',return_value=old),mock.patch.object(m,'process',return_value={'MainPID':'2'}),mock.patch.object(m,'readable'),mock.patch.object(m.os,'chown') as ch,mock.patch.object(m.os,'chmod') as cm:
   r=m.protect(PROFILE,None);self.assertEqual(r['changes_required'],3);self.assertFalse(r['applied']);ch.assert_not_called();cm.assert_not_called()
 def test_process_missing(self):
  with self.assertRaises(m.Stop):m.process(lambda a:types.SimpleNamespace(returncode=0,stdout='ActiveState=inactive\nMainPID=0\n'))
 def test_promtool_failure(self):
  with self.assertRaises(m.Stop):m.readable(lambda a:types.SimpleNamespace(returncode=1))
 def test_process_identity(self):self.assertEqual(m.process(lambda a:types.SimpleNamespace(returncode=0,stdout='ActiveState=active\nMainPID=9\nActiveEnterTimestampMonotonic=7\n'))['MainPID'],'9')
if __name__=='__main__':unittest.main()
