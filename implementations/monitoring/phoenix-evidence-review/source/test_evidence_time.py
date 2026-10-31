import datetime,math,unittest
from evidence_time import artifact_time,parse_time,observation_stale
NOW=1800000000
class EvidenceTimeTests(unittest.TestCase):
 def test_observation_precedes_fresh_file_copy(self):
  r=artifact_time({'observed_at':NOW-3600},NOW,NOW,600);self.assertTrue(r['stale']);self.assertEqual(r['age_seconds'],3600);self.assertEqual(r['timestamp_field'],'observed_at')
 def test_iso_and_epoch_seconds_and_milliseconds_agree(self):
  stamp=datetime.datetime.fromtimestamp(NOW,datetime.timezone.utc).isoformat()
  for value in [NOW,NOW*1000,str(NOW),stamp]:self.assertEqual(parse_time(value),NOW)
 def test_naive_iso_retains_existing_utc_policy(self):self.assertEqual(parse_time('2027-01-15T08:00:00'),datetime.datetime(2027,1,15,8,tzinfo=datetime.timezone.utc).timestamp())
 def test_explicit_unknown_does_not_fall_back_to_wrapper(self):
  r=artifact_time({'observed_at':None,'generated_at':NOW},NOW,NOW,600);self.assertFalse(r['available']);self.assertIsNone(r['observed_at'])
 def test_malformed_time_does_not_use_file_mtime(self):self.assertFalse(artifact_time({'generated_at':'invalid'},NOW,NOW,600)['available'])
 def test_missing_producer_time_is_explicit_file_evidence(self):
  r=artifact_time({},NOW,NOW,600);self.assertTrue(r['available']);self.assertEqual(r['timestamp_basis'],'file_mtime');self.assertEqual(r['timestamp_state'],'unverified')
 def test_future_timestamp_cannot_be_current(self):
  r=artifact_time({'timestamp':NOW+3600},NOW,NOW,600);self.assertTrue(r['stale']);self.assertEqual(r['timestamp_state'],'future');self.assertEqual(r['clock_skew_seconds'],3600)
 def test_small_clock_tolerance_is_bounded(self):
  self.assertFalse(artifact_time({'observed_at':NOW+5},NOW,NOW,600)['stale']);self.assertTrue(artifact_time({'observed_at':NOW+6},NOW,NOW,600)['stale'])
 def test_nonfinite_boolean_and_nonpositive_times_rejected(self):
  for value in [True,False,float('nan'),float('inf'),0,-1,{},[],None,'']:
   with self.subTest(value=type(value).__name__),self.assertRaises((ValueError,OverflowError,OSError)):parse_time(value)
 def test_producer_unavailability_is_preserved(self):self.assertFalse(artifact_time({'observed_at':NOW,'available':False},NOW,NOW,600)['available'])
 def test_invalid_availability_not_promoted(self):self.assertFalse(artifact_time({'observed_at':NOW,'available':'false'},NOW,NOW,600)['available'])
 def test_malformed_freshness_limit_rejected(self):
  for limit in [True,0,-1,float('inf'),'60']:
   with self.subTest(limit=limit),self.assertRaises(ValueError):artifact_time({'observed_at':NOW},NOW,NOW,limit)
 def test_no_freshness_policy_is_not_an_implicit_expiry(self):self.assertFalse(artifact_time({'generated_at':NOW-100000},NOW,NOW,None)['stale'])
 def test_field_precedence_is_stable(self):self.assertEqual(artifact_time({'updated_at':NOW,'timestamp':NOW-10,'generated_at':NOW-20,'observed_at':NOW-30},NOW,NOW,600)['age_seconds'],30)
 def test_producer_stale_flag_remains_stale(self):
  r=artifact_time({'observed_at':NOW,'stale':True},NOW,NOW,600);self.assertTrue(r['stale']);self.assertEqual(r['timestamp_state'],'stale')
 def test_invalid_stale_flag_is_not_current(self):
  r=artifact_time({'observed_at':NOW,'stale':'false'},NOW,NOW,600);self.assertFalse(r['available']);self.assertEqual(r['timestamp_state'],'invalid')
 def test_explicit_null_stale_flag_uses_observation_policy(self):self.assertFalse(artifact_time({'observed_at':NOW,'stale':None},NOW,NOW,600)['stale'])
class EnvelopeTimeTests(unittest.TestCase):
 def test_future_route_envelope_is_stale(self):self.assertTrue(observation_stale({'observed_at':NOW+6},180,NOW))
 def test_upstream_stale_flag_is_not_cleared_by_wrapper(self):self.assertTrue(observation_stale({'observed_at':NOW,'stale':True},180,NOW))
 def test_current_observation_is_usable(self):self.assertFalse(observation_stale({'observed_at':NOW},180,NOW))
 def test_malformed_unknown_and_unavailable_evidence_is_stale(self):
  for value in [None,{}, {'observed_at':True},{'observed_at':'bad'},{'observed_at':NOW,'available':False}]:
   with self.subTest(value=type(value).__name__):self.assertTrue(observation_stale(value,180,NOW))
if __name__=='__main__':unittest.main()
