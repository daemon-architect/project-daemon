import datetime,unittest
import auxiliary_activation as a
NOW=1800000000
ROW={'LoadState':'loaded','ActiveState':'active','MainPID':'12','PartOf':'','PropagatesStopTo':'','BindsTo':''}
class PolicyTests(unittest.TestCase):
 def test_exact_scope(self):self.assertEqual(set(a.UNITS),{'rngd.service','clamav-freshclam.service','fwupd.service'});self.assertNotIn('NetworkManager.service',a.UNITS)
 def test_active_replaced_service_is_eligible(self):self.assertTrue(a.eligible(ROW,True))
 def test_current_service_not_restarted(self):self.assertFalse(a.eligible(ROW,False))
 def test_stopped_service_not_started(self):self.assertFalse(a.eligible({**ROW,'ActiveState':'inactive'},True))
 def test_missing_service_not_started(self):self.assertFalse(a.eligible({**ROW,'LoadState':'not-found'},True))
 def test_dependent_service_not_restarted(self):
  for key in ['PartOf','PropagatesStopTo','BindsTo']:self.assertFalse(a.eligible({**ROW,key:'other.service'},True))
 def test_pid_zero_refused(self):self.assertFalse(a.eligible({**ROW,'MainPID':'0'},True))
 def test_new_day_gets_bounded_budget(self):row,allowed=a.budget({'rngd.service':{'day':'2000-01-01','attempts':3,'last_at':NOW}},'rngd.service',NOW);self.assertTrue(allowed);self.assertEqual(row['attempts'],0)
 def test_daily_limit_stops_retry(self):
  day=datetime.datetime.fromtimestamp(NOW,datetime.timezone.utc).date().isoformat();self.assertFalse(a.budget({'rngd.service':{'day':day,'attempts':3,'last_at':NOW-10000}},'rngd.service',NOW)[1])
 def test_cooldown_stops_retry(self):
  day=datetime.datetime.fromtimestamp(NOW,datetime.timezone.utc).date().isoformat();self.assertFalse(a.budget({'rngd.service':{'day':day,'attempts':1,'last_at':NOW-899}},'rngd.service',NOW)[1]);self.assertTrue(a.budget({'rngd.service':{'day':day,'attempts':1,'last_at':NOW-900}},'rngd.service',NOW)[1])
if __name__=='__main__':unittest.main()
