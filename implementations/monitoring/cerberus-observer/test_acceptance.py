import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import native_acceptance as a


def valid():
 return {'accepted':True,'cases':{k:True for k in a.CASES},'owned_child_still_running':False,
   'elapsed_samples':{'deadline_seconds':.16,'child_tree_seconds':.16,'kill_grace_seconds':1.17}}

class Acceptance(unittest.TestCase):
 def test_complete_exact_native_cases(self):self.assertEqual(a.validate(valid()),valid())
 def test_missing_unknown_false_or_boolean_like_cases_refused(self):
  values=[]
  d=valid();d['cases'].pop(next(iter(d['cases'])));values.append(d)
  d=valid();d['cases']['unexpected']=True;values.append(d)
  for value in [False,1,'true',None]:
   d=valid();d['cases']['output_exceeded']=value;values.append(d)
  for d in values:
   with self.assertRaises(ValueError):a.validate(d)
 def test_leftover_child_or_bad_timing_refused(self):
  d=valid();d['owned_child_still_running']=True
  with self.assertRaises(ValueError):a.validate(d)
  for value in [True,float('nan'),float('inf'),-1,0,2]:
   d=valid();d['elapsed_samples']['deadline_seconds']=value
   with self.assertRaises(ValueError):a.validate(d)
 def test_production_template_embeds_exact_tested_helper_once(self):
  helper=(a.BASE/'observed_command.php').read_text().removeprefix('<?php\n').rstrip()
  template=(a.BASE/'daemon-phoenix-observe.php.in').read_text()
  self.assertIn(helper,template);self.assertEqual(template.count('function observed_command('),1);self.assertEqual(template.count('function complete_observation('),1)
 def test_source_pins_bind_exact_fixture_and_helper(self):self.assertEqual(set(a.sources()),{'observed_command.php','fixture_cases.php'})
 def test_changed_source_refused_before_native_execution(self):
  m={'files':{'observed_command.php':'0'*64,'fixture_cases.php':'0'*64}}
  with patch.object(a.json,'loads',return_value=m),self.assertRaises(ValueError):a.sources()
 def test_other_platform_refused_before_temporary_files_or_process(self):
  with patch.object(a,'sources',return_value={}),patch.object(a.platform,'system',return_value='Linux'),patch.object(a.tempfile,'mkdtemp') as mkdir,patch.object(a.subprocess,'run') as run:
   with self.assertRaises(ValueError):a.run()
   mkdir.assert_not_called();run.assert_not_called()
 def test_owned_success_removes_prefix_and_returns_aggregate_only(self):
  with tempfile.TemporaryDirectory() as temp:
   prefix=Path(temp)/'owned';prefix.mkdir();q=a.subprocess.CompletedProcess([],0,json.dumps(valid()),'')
   with patch.object(a,'sources',return_value={'observed_command.php':b'helper','fixture_cases.php':b'fixture'}),patch.object(a.platform,'system',return_value='FreeBSD'),patch.object(a.os,'access',return_value=True),patch.object(a.tempfile,'mkdtemp',return_value=str(prefix)),patch.object(a.subprocess,'run',return_value=q) as run:
    r=a.run();self.assertTrue(r['accepted']);self.assertTrue(r['fixture_cleanup_verified']);self.assertEqual(r['production_controls_submitted'],0);self.assertFalse(prefix.exists());self.assertEqual(run.call_args.args[0][:5],['/bin/timeout','-k','1','20','/usr/local/bin/php'])
 def test_failed_fixture_remains_private_and_not_accepted(self):
  with tempfile.TemporaryDirectory() as temp:
   prefix=Path(temp)/'owned';prefix.mkdir();q=a.subprocess.CompletedProcess([],1,'','PRIVATE_DIAGNOSTIC')
   with patch.object(a,'sources',return_value={'observed_command.php':b'helper','fixture_cases.php':b'fixture'}),patch.object(a.platform,'system',return_value='FreeBSD'),patch.object(a.os,'access',return_value=True),patch.object(a.tempfile,'mkdtemp',return_value=str(prefix)),patch.object(a.subprocess,'run',return_value=q):
    r=a.run();self.assertFalse(r['accepted']);self.assertTrue(prefix.exists());self.assertEqual((prefix/'failure-private.log').stat().st_mode&0o777,0o600);self.assertNotIn('PRIVATE_DIAGNOSTIC',json.dumps(r))

if __name__=='__main__':unittest.main()
