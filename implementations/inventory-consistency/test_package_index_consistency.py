import unittest,json
from unittest.mock import patch,MagicMock
import package_index_consistency as m
class ConsistencyTests(unittest.TestCase):
 def agents(self):return [{'id':'000','inventory':{'available':True,'package_count':445}},{'id':'001','inventory':{'available':False}}]
 def test_missing_manager_is_mismatch_not_healthy(self):
  a=self.agents();m.assign(a,{'001':192},10,True)
  self.assertFalse(a[0]['inventory']['index_count_match']);self.assertEqual(a[0]['inventory']['indexed_package_count'],0)
  self.assertIsNone(a[1]['inventory']['index_count_match'])
 def test_outage_does_not_turn_into_zero_inventory(self):
  a=self.agents();m.assign(a,{},10,False)
  self.assertEqual(a[0]['inventory']['package_count'],445);self.assertIsNone(a[0]['inventory']['indexed_package_count'])
 def test_manager_included_and_match_is_explicit(self):
  a=self.agents();m.assign(a,{'000':445},10,True);self.assertTrue(a[0]['inventory']['index_count_match'])
 def test_partial_results_never_accepted(self):
  for fault in ['timeout','shards','truncated','inexact']:
   d={'timed_out':fault=='timeout','_shards':{'failed':int(fault=='shards')},'aggregations':{'agents':{'buckets':[{'key':'000','doc_count':445}],'sum_other_doc_count':int(fault=='truncated'),'doc_count_error_upper_bound':int(fault=='inexact')}}}
   response=MagicMock();response.__enter__.return_value.read.return_value=json.dumps(d).encode()
   with patch.object(m.ssl,'create_default_context',return_value=MagicMock()),patch.object(m.urllib.request,'urlopen',return_value=response):
    a=self.agents();m.enrich(a);self.assertFalse(a[0]['inventory']['index_available'],fault)
if __name__=='__main__':unittest.main()
