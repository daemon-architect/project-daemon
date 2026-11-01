import copy,unittest
import reconcile_registry as c
class ContractTests(unittest.TestCase):
 def registry(self):return [{'name':'OTHER','timers':['other.timer'],'opaque':{'retain':True}},{'name':c.TARGET,'timers':['backup.timer',c.RETIRED],'services':['unchanged.service'],'timer_exceptions':[{'unit':'example.timer','kind':'unchanged'}],'identity_file':'protected fixture'}]
 def test_only_known_timer_requirement_changes(self):
  old=self.registry();snapshot=copy.deepcopy(old);new,changed=c.plan(old);self.assertTrue(changed);self.assertEqual(old,snapshot);self.assertEqual(new[0],old[0]);self.assertEqual({k:v for k,v in new[1].items() if k!='timers'},{k:v for k,v in old[1].items() if k!='timers'});self.assertEqual(set(new[1]['timers']),{'backup.timer',*c.CURRENT})
 def test_current_registry_is_idempotent(self):
  first,_=c.plan(self.registry());second,changed=c.plan(first);self.assertFalse(changed);self.assertEqual(first,second)
 def test_missing_or_duplicate_identity_is_refused(self):
  for value in [[],[{'name':'OTHER','timers':['a.timer']}],self.registry()+[self.registry()[1]]]:
   with self.assertRaises(ValueError):c.plan(value)
 def test_unknown_transition_is_not_silently_accepted(self):
  value=self.registry();value[1]['timers']=['backup.timer']
  with self.assertRaisesRegex(ValueError,'Unknown'):c.plan(value)
if __name__=='__main__':unittest.main()
