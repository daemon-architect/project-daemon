import unittest
from agent_guard import missing_paths,candidate,permitted,LOG_PATHS
class GuardTests(unittest.TestCase):
 def test_only_missing_approved_paths_added(self):
  s='<ossec_config><localfile><location>'+LOG_PATHS[0]+'</location></localfile></ossec_config>';missing=missing_paths(s,LOG_PATHS);self.assertEqual(len(missing),3);self.assertEqual(missing_paths(candidate(s,missing),LOG_PATHS),[])
 def test_existing_configuration_preserved(self):
  s='<ossec_config><!--keep--><client><server><address>example.invalid</address></server></client></ossec_config>';self.assertIn('<!--keep-->',candidate(s,LOG_PATHS));self.assertIn('<address>example.invalid</address>',candidate(s,LOG_PATHS))
 def test_no_paths_added_to_non_log_host(self):self.assertEqual(missing_paths('<ossec_config/>',[]),[])
 def test_throttle(self):self.assertFalse(permitted([{'at':9900}],10000));self.assertTrue(permitted([{'at':8000}],10000));self.assertFalse(permitted([{'at':1},{'at':2},{'at':3}],10000))
 def test_invalid_xml_rejected(self):
  with self.assertRaises(Exception):missing_paths('<bad',LOG_PATHS)
if __name__=='__main__':unittest.main()
