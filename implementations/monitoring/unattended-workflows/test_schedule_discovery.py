import unittest
from automation_probe import timer_scope, evaluate
class ScheduleDiscoveryTests(unittest.TestCase):
 def test_new_schedule_is_included_without_registry_edit(self):
  x=timer_scope(['old.timer'],'old.timer enabled enabled\nnew.timer enabled disabled\n')
  self.assertEqual(x['timers'],['new.timer','old.timer']);self.assertEqual(x['newly_observed_timers'],['new.timer'])
 def test_registered_disabled_or_removed_units_remain_required(self):
  x=timer_scope(['missing.timer','disabled.timer'],'')
  self.assertEqual(len(x['timers']),2)
 def test_runtime_enabled_and_template_instances(self):
  x=timer_scope([], 'check@storage.timer enabled-runtime -\n')
  self.assertEqual(x['timers'],['check@storage.timer'])
 def test_deduplication(self):
  x=timer_scope(['a.timer','a.timer'],'a.timer enabled enabled\na.timer enabled disabled\n')
  self.assertEqual(x['registered_timer_count'],1);self.assertEqual(x['discovered_timer_count'],1)
 def test_invalid_inventory_is_not_silently_healthy(self):
  for value in ['bad.service enabled enabled','x.timer disabled enabled','x.timer','x;id.timer enabled enabled']:
   with self.assertRaises(ValueError):timer_scope([],value)
 def test_invalid_config(self):
  for value in ['x.timer',[None],['x.service']]:
   with self.assertRaises(ValueError):timer_scope(value,'')
 def test_bound(self):
  with self.assertRaises(ValueError):timer_scope(['a.timer','b.timer'],'c.timer enabled enabled',2)
 def test_discovered_worker_failure_still_alerts(self):
  scope=timer_scope([], 'new.timer enabled enabled')
  issues=evaluate([{'Id':scope['timers'][0],'ActiveState':'failed','UnitFileState':'enabled'}],[],[])
  self.assertEqual(issues[0]['kind'],'schedule')
if __name__=='__main__':unittest.main()
