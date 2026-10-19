import unittest
from cumulative_progress import reconcile
class ProgressTests(unittest.TestCase):
 def setUp(self):self.c={'identity':'sender','estimated_stream_bytes':1000};self.s={'available':True,'identity':'sender','written_bytes':500,'observed_at':100}
 def test_rate(self):
  a=reconcile(dict(self.s,written_bytes=400,observed_at=80),{},self.c,80);b=reconcile(self.s,a,self.c,100)
  self.assertEqual(b['percent'],50);self.assertEqual(b['rate_bytes_per_second'],5);self.assertEqual(b['eta_seconds'],100)
 def test_restart(self):self.assertFalse(reconcile(dict(self.s,identity='other'),{},self.c,100)['available'])
 def test_stale(self):self.assertFalse(reconcile(self.s,{},self.c,400)['available'])
 def test_reset(self):self.assertFalse(reconcile(self.s,{'identity':'sender','samples':[{'at':80,'bytes':600}]},self.c,100)['available'])
 def test_no_sample_eta(self):self.assertIsNone(reconcile(self.s,{},self.c,100)['eta_seconds'])
if __name__=='__main__':unittest.main()
