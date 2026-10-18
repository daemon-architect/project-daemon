import unittest
from coverage_notifications import transition
class NotificationTests(unittest.TestCase):
 def issue(self):return {'issues':[{'id':'host:connection','system':'HOST','kind':'connection','severity':'critical'}]}
 def test_delay(self):
  a,s=transition(self.issue(),{},100);self.assertEqual(a,[]);a,s=transition(self.issue(),s,399);self.assertEqual(a,[])
 def test_send_and_resolve(self):
  _,s=transition(self.issue(),{},100);a,s=transition(self.issue(),s,401);self.assertEqual(len(a),1);a,s=transition({'issues':[]},s,402);self.assertEqual(len(a),1);self.assertEqual(s['issues'],{})
 def test_stable_identity_for_dedup(self):
  _,s=transition(self.issue(),{},100);a,s=transition(self.issue(),s,401);b,s=transition(self.issue(),s,500);self.assertEqual(a[0]['labels'],b[0]['labels']);self.assertEqual(a[0]['startsAt'],b[0]['startsAt'])
 def test_invalid_identity_rejected(self):
  h=self.issue();h['issues'][0]['system']='bad\nlabel';self.assertEqual(transition(h,{},100)[1]['issues'],{})
if __name__=='__main__':unittest.main()
