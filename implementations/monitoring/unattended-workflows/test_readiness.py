import unittest
from readiness import wait_ready
class ReadinessTests(unittest.TestCase):
 def runner(self, answers):
  now=[0];calls=[];answers=iter(answers)
  def check():
   calls.append(now[0]);a=next(answers,False)
   if isinstance(a,Exception):raise a
   return a
  def sleep(n):now[0]+=n
  return wait_ready(check,timeout=6,interval=2,clock=lambda:now[0],sleep=sleep),calls
 def test_delayed_listener(self):
  result,calls=self.runner([OSError(),False,True]);self.assertTrue(result);self.assertEqual(calls,[0,2,4])
 def test_wrong_certificate_never_accepted(self):
  result,calls=self.runner([False]*10);self.assertFalse(result);self.assertEqual(calls[-1],6)
 def test_immediate_success(self):
  result,calls=self.runner([True]);self.assertTrue(result);self.assertEqual(calls,[0])
 def test_invalid_budget(self):
  with self.assertRaises(ValueError):wait_ready(lambda:True,timeout=0)
if __name__=='__main__':unittest.main()
