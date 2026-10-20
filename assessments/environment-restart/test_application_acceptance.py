import unittest
from unittest.mock import patch
import application_acceptance as a
class Acceptance(unittest.TestCase):
 def test_running_guests_alone_do_not_pass(self):
  c={'forge':'host','targets':{'media':{'address':'host','units':['service']}}}
  with patch.object(a,'remote',side_effect=[{'state':'BOOT_INFRASTRUCTURE_PASS'},{'ok':False}]):
   self.assertEqual(a.cycle(c)['state'],'WAITING_FOR_SERVICE_READINESS')
 def test_host_failure_prevents_pass(self):
  c={'forge':'host','targets':{'media':{'address':'host','units':['service']}}}
  with patch.object(a,'remote',side_effect=[{'state':'RESTART_ABORTED'},{'ok':True}]):
   self.assertEqual(a.cycle(c)['state'],'WAITING_FOR_SERVICE_READINESS')
 def test_all_probes_and_host_pass(self):
  c={'forge':'host','targets':{'media':{'address':'host','units':['service']}}}
  with patch.object(a,'remote',side_effect=[{'state':'BOOT_INFRASTRUCTURE_PASS'},{'ok':True}]):
   self.assertEqual(a.cycle(c)['state'],'PASS_BOUNDED_SERVICE_ACCEPTANCE')
if __name__=='__main__':unittest.main()
