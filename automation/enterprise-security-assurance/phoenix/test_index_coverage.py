import io,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch,MagicMock
import index_coverage as m
class IndexTests(unittest.TestCase):
 def run_query(self,response):
  with tempfile.TemporaryDirectory() as d,patch.object(m,'CACHE',Path(d)/'state.json'),patch.object(m.ssl,'create_default_context',return_value=MagicMock()),patch.object(m.urllib.request,'urlopen',return_value=io.BytesIO(json.dumps(response).encode())) as req:
   result=m.collect();query=json.loads(req.call_args.args[0].data);return result,query
 def test_source_attribution_and_bounded_query(self):
  v,q=self.run_query({'_shards':{'failed':0},'aggregations':{'sources':{'buckets':{'RelayX':{'doc_count':0,'latest':{}}}}}})
  self.assertTrue(v['available']);self.assertEqual(v['sources'][0]['alerts'],0);self.assertEqual(q['size'],0);self.assertEqual(len(q['aggs']['sources']['filters']['filters']),4)
 def test_partial_results_rejected(self):self.assertFalse(self.run_query({'_shards':{'failed':1}})[0]['available'])
 def test_timeout_rejected(self):self.assertFalse(self.run_query({'timed_out':True})[0]['available'])
if __name__=='__main__':unittest.main()
