import unittest
from argus_paging import recent_hits
class Paging(unittest.TestCase):
 def fake(self,pages):
  calls=[]
  def request(path,method,body):
   calls.append((path,method,body))
   if '/_pit?' in path:return {'id':'initial-context','_shards':{'failed':0}}
   if method=='DELETE':return {'succeeded':True}
   return pages.pop(0)
  return calls,request
 def reply(self,ids,total,pit='rotated-context',**extra):return {'pit_id':pit,'hits':{'total':{'value':total,'relation':'eq'},'hits':[{'_id':str(x),'sort':['same-timestamp',x]} for x in ids]},**extra}
 def test_more_than_first_page_and_timestamp_ties(self):
  calls,request=self.fake([self.reply([4,3],4),self.reply([2,1],4,pit='latest-context')]);hits,stats=recent_hits('detections',request,page_size=2);self.assertEqual([x['_id'] for x in hits],['1','2','3','4']);self.assertTrue(stats['complete']);self.assertEqual(calls[2][2]['search_after'],['same-timestamp',3]);self.assertEqual(calls[2][2]['pit']['id'],'rotated-context');self.assertEqual(calls[-1][2]['id'],'latest-context')
 def test_fixed_time_window_across_pages(self):
  calls,request=self.fake([self.reply([4,3],4),self.reply([2,1],4)]);recent_hits('detections',request,page_size=2);self.assertEqual(calls[1][2]['query'],calls[2][2]['query'])
 def test_bound_is_explicitly_incomplete(self):
  calls,request=self.fake([self.reply([9,8],20)]);hits,stats=recent_hits('detections',request,page_size=2,max_pages=1);self.assertFalse(stats['complete']);self.assertEqual(len(hits),2);self.assertEqual(calls[-1][1],'DELETE')
 def test_timeout_not_healthy_and_context_closed(self):
  calls,request=self.fake([self.reply([],0,timed_out=True)])
  with self.assertRaises(RuntimeError):recent_hits('detections',request)
  self.assertEqual(calls[-1][1],'DELETE')
 def test_failed_shard_is_not_complete(self):
  calls,request=self.fake([self.reply([],0,_shards={'failed':1})])
  with self.assertRaises(RuntimeError):recent_hits('detections',request)
  self.assertEqual(calls[-1][1],'DELETE')
 def test_missing_cursor_is_not_acknowledged(self):
  calls,request=self.fake([{'hits':{'total':1,'hits':[{'_id':'1'}]}}])
  with self.assertRaises(ValueError):recent_hits('detections',request)
 def test_repeated_cursor_stops(self):
  calls,request=self.fake([self.reply([2,1],4),self.reply([2,1],4)])
  with self.assertRaises(ValueError):recent_hits('detections',request,page_size=2)
 def test_zero_hits_is_valid_empty_result(self):
  calls,request=self.fake([self.reply([],0)]);hits,stats=recent_hits('detections',request);self.assertEqual(hits,[]);self.assertTrue(stats['complete'])
 def test_cleanup_failure_is_visible(self):
  calls,wrapped=self.fake([self.reply([],0)])
  def request(path,method,body):return {'succeeded':False} if method=='DELETE' else wrapped(path,method,body)
  with self.assertRaises(RuntimeError):recent_hits('detections',request)
if __name__=='__main__':unittest.main()
