import copy,unittest
import delivery_query as q
class QueryCompleteness(unittest.TestCase):
 def setUp(self):
  self.probes={'HOST-A':{'probe_id':'a'*32,'expected_hostname':'host-a.example.invalid','started_at':1000}};self.data={'timed_out':False,'_shards':{'total':3,'successful':3,'failed':0},'hits':{'total':{'value':1,'relation':'eq'},'hits':[{'_source':{'message':'marker '+'a'*32,'host':{'name':'host-a.example.invalid'},'event':{'dataset':'system.syslog'}}}]}}
 def assess(self,data):return q.classify(self.probes,data)['HOST-A']
 def test_complete_matching_marker_and_identity_pass(self):
  r=self.assess(self.data);self.assertEqual(r['state'],'verified');self.assertIs(r['partial'],False);self.assertIs(r['source_identity_matched'],True)
 def test_threshold_total_cannot_be_verified(self):
  self.data['hits']['total']['relation']='gte';r=self.assess(self.data);self.assertEqual(r['state'],'unverified');self.assertIs(r['partial'],True)
 def test_missing_shard_or_timeout_metadata_cannot_be_verified(self):
  for field in ['timed_out','_shards']:
   d=copy.deepcopy(self.data);d.pop(field);self.assertNotEqual(self.assess(d)['state'],'verified')
  for field in ['total','successful','failed']:
   d=copy.deepcopy(self.data);d['_shards'].pop(field);self.assertNotEqual(self.assess(d)['state'],'verified')
 def test_failed_or_incomplete_shards_and_timeout_remain_unverified(self):
  for changes in [{'timed_out':True},{'_shards':{'total':3,'successful':2,'failed':1}},{'_shards':{'total':3,'successful':2,'failed':0}}]:
   d={**self.data,**changes};self.assertNotEqual(self.assess(d)['state'],'verified')
 def test_truncated_or_more_than_one_hundred_hits_are_partial(self):
  for count in [2,101]:
   d=copy.deepcopy(self.data);d['hits']['total']['value']=count;self.assertIs(self.assess(d)['partial'],True)
 def test_wrong_identity_is_review_even_with_known_marker(self):
  self.data['hits']['hits'][0]['_source']['host']['name']='other.example.invalid';r=self.assess(self.data);self.assertEqual(r['state'],'identity-review');self.assertIs(r['source_identity_matched'],False)
 def test_malformed_hits_never_raise_or_verify(self):
  for hit in [None,{}, {'_source':[]},{'_source':{'message':{'marker':'a'*32},'host':{'name':'host-a'}}}]:
   d=copy.deepcopy(self.data);d['hits']['hits']=[hit];self.assertNotEqual(self.assess(d)['state'],'verified')
 def test_boolean_or_negative_counts_cannot_verify(self):
  for value in [True,-1,None,'1']:
   d=copy.deepcopy(self.data);d['hits']['total']['value']=value;self.assertNotEqual(self.assess(d)['state'],'verified')
 def test_legacy_integer_exact_total_supported(self):
  self.data['hits']['total']=1;self.assertEqual(self.assess(self.data)['state'],'verified')
 def test_empty_complete_response_is_unverified(self):
  self.data['hits']={'total':{'value':0,'relation':'eq'},'hits':[]};r=self.assess(self.data);self.assertEqual(r['state'],'unverified');self.assertIs(r['partial'],False)
if __name__=='__main__':unittest.main()
