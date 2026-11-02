import copy,unittest
import register_guard as r
class Registry(unittest.TestCase):
 def test_exact_target_only_preservation_and_repeat(self):
  old=[{'name':'OTHER','timers':['other.timer'],'services':['other.service']},{'name':r.TARGET,'timers':['app.timer'],'private_reference':'not-changed'}];before=copy.deepcopy(old);new,changed=r.plan(old);self.assertTrue(changed);self.assertEqual(old,before);self.assertEqual(new[0],old[0]);self.assertEqual(new[1]['private_reference'],old[1]['private_reference']);self.assertIn(r.TIMER,new[1]['timers']);self.assertEqual(r.plan(new),(new,False))
 def test_missing_or_duplicate_target_stops(self):
  for value in [[{'name':'OTHER','timers':[]}],[{'name':r.TARGET,'timers':[]}]*2]:
   with self.assertRaises(ValueError):r.plan(value)
 def test_invalid_timer_input_stops(self):
  for timers in [None,'string',['unexpected.service']]:
   with self.assertRaises(ValueError):r.plan([{'name':r.TARGET,'timers':timers}])
if __name__=='__main__':unittest.main()
