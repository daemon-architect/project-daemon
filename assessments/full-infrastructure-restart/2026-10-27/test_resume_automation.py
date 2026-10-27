import unittest,pathlib,tempfile
from unittest.mock import patch
import resume_automation as r
class Recovery(unittest.TestCase):
 def choose(self,host,units,**kw):
  values={'quorate':True,'pools_ready':True,'mounts_ready':True,'full_health':False};values.update(kw);return r.choose(host,units,**values)
 def test_backups_resume_with_surviving_quorate_node(self):self.assertEqual(self.choose('forge',['daemon-critical-backup-replica.timer']),(['daemon-critical-backup-replica.timer'],[]))
 def test_installation_and_offline_backup_remain_held(self):
  for unit in r.FULL_HEALTH_REQUIRED:self.assertEqual(self.choose('ctrl',[unit]),([],[unit]))
 def test_complete_cluster_allows_original_schedule_restoration(self):self.assertEqual(self.choose('ctrl',['daemon-hypervisor-updates.timer'],full_health=True),(['daemon-hypervisor-updates.timer'],[]))
 def test_offline_node_never_contacted_for_restoration(self):self.assertEqual(self.choose('forge02',['pve-daily-update.timer']),([],['pve-daily-update.timer']))
 def test_unhealthy_dependencies_hold_backups(self):
  for key in ['quorate','pools_ready','mounts_ready']:self.assertEqual(self.choose('forge',['daemon-critical-backup-replica.timer'],**{key:False}),([],['daemon-critical-backup-replica.timer']))
 def test_unrecognized_checkpoint_unit_rejected(self):
  with self.assertRaises(ValueError):self.choose('forge',['unrelated.timer'])
 def test_unrecognized_host_rejected(self):
  with self.assertRaises(ValueError):self.choose('other',[])
if __name__=='__main__':unittest.main()

class InactiveCheckpoint(unittest.TestCase):
 def test_missing_checkpoint_does_not_import_or_contact_transport(self):
  with tempfile.TemporaryDirectory() as d,patch.object(r,'B',pathlib.Path(d)):r.main()
 def test_completed_recovery_does_not_repeat(self):
  with tempfile.TemporaryDirectory() as d:
   b=pathlib.Path(d);(b/'automation-recovery-complete').touch()
   with patch.object(r,'B',b):r.main()

class TemporarySwitchRecovery(unittest.TestCase):
 def test_temporary_path_holds_schedule_release_before_transport_import(self):
  with tempfile.TemporaryDirectory() as d:
   b=pathlib.Path(d);(b/'temporary-switch-recovery-active').touch()
   with patch.object(r,'B',b):r.main()
