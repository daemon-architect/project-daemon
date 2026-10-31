import copy,unittest
from automation_probe import provenance_evidence
NOW=2000000000

def sample():
 rows=[]
 for app in ['Sonarr','Radarr','Prowlarr']:
  rows.append({'app':app,'observed_at':NOW-20,'state':'matches_reference','counts':{'matches':10,'different':0,'missing':0,'unreadable':0,'unexpected':0},'version_components':[1,2,3,4],'reference_antivirus_passed':True,'signature_age_seconds':1000,'aide_paths_matching_reference':5,'baseline_changed':False,'private_detail':'must not escape'})
 return {'schema_version':1,'observed_at':NOW-10,'apps':rows,'baseline_accepted':False}
class ForwardingTests(unittest.TestCase):
 def test_complete_bounded_result(self):self.assertTrue(provenance_evidence(sample(),NOW)['available'])
 def test_private_extra_fields_not_forwarded(self):self.assertNotIn('private_detail',str(provenance_evidence(sample(),NOW)))
 def test_stale_future_and_nonfinite_outer_times_rejected(self):
  for t in [NOW-36*3600-1,NOW+1,float('nan'),True]:
   d=sample();d['observed_at']=t;self.assertFalse(provenance_evidence(d,NOW)['available'])
 def test_missing_duplicate_unknown_app_rejected(self):
  for rows in [sample()['apps'][:2],[sample()['apps'][0]]*3,[dict(sample()['apps'][0],app='Unknown')]+sample()['apps'][1:]]:
   d=sample();d['apps']=rows;self.assertFalse(provenance_evidence(d,NOW)['available'])
 def test_bool_negative_oversize_counts_rejected(self):
  for count in [True,-1,20001]:
   d=sample();d['apps'][0]['counts']['matches']=count;self.assertFalse(provenance_evidence(d,NOW)['available'])
 def test_false_clean_state_rejected(self):
  d=sample();d['apps'][0]['counts']['different']=1;self.assertFalse(provenance_evidence(d,NOW)['available'])
 def test_review_keeps_actual_counts(self):
  d=sample();d['apps'][0]['state']='review_required';d['apps'][0]['counts']['different']=1;r=provenance_evidence(d,NOW);self.assertTrue(r['available']);self.assertEqual(r['apps'][0]['counts']['different'],1)
 def test_failed_antivirus_stale_signatures_or_baseline_drift_rejected(self):
  for key,value in [('reference_antivirus_passed',False),('signature_age_seconds',48*3600+1),('baseline_changed',True)]:
   d=sample();d['apps'][0][key]=value;self.assertFalse(provenance_evidence(d,NOW)['available'])
 def test_unavailable_row_does_not_hide_other_results(self):
  d=sample();d['apps'][0]={'app':'Sonarr','observed_at':NOW-20,'state':'unavailable','reason':'private exception'};r=provenance_evidence(d,NOW);self.assertFalse(r['available']);self.assertTrue(r['apps'][1]['available']);self.assertNotIn('private exception',str(r))
 def test_version_and_matching_count_must_be_bounded(self):
  for key,value in [('version_components',[1,2,3]),('aide_paths_matching_reference',11)]:
   d=sample();d['apps'][0][key]=value;self.assertFalse(provenance_evidence(d,NOW)['available'])
if __name__=='__main__':unittest.main()
