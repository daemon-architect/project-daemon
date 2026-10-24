import unittest
import aggregate
class IndexGrace(unittest.TestCase):
 def apply(self,age,state='unverified',partial=False,count=0):
  row={'name':'host','collection_state':'healthy','state':'healthy','delivery':{'started_at':1000,'state':'pending'}}
  aggregate.finish_delivery([row],{'checked_at':1000+age,'sources':{'host':{'state':state,'partial':partial,'indexed_count':count}}});return row
 def test_recent_empty_is_pending_never_verified(self):
  r=self.apply(2);self.assertEqual(r['delivery']['state'],'pending');self.assertEqual(r['state'],'review');self.assertNotIn('last_verified_at',r['delivery']);self.assertIn('awaiting indexing',r['reason'])
 def test_expired_grace_is_unverified(self):self.assertEqual(self.apply(120)['delivery']['state'],'unverified')
 def test_partial_failure_not_excused(self):self.assertEqual(self.apply(2,partial=True)['delivery']['state'],'unverified')
 def test_identity_failure_not_excused(self):self.assertEqual(self.apply(2,state='identity-review',count=1)['delivery']['state'],'identity-review')
 def test_clock_reversal_not_excused(self):self.assertEqual(self.apply(-1)['delivery']['state'],'unverified')
if __name__=='__main__':unittest.main()
