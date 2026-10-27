import json,pathlib,tempfile,unittest
from unittest.mock import patch
import forge_restart as w
class Guards(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
  self.b=pathlib.Path(self.tmp.name);(self.b/'host-plan.json').write_text(json.dumps({'boot_id':'old'}))
  self.calls=[]
 def fake(self,args,timeout=60):
  self.calls.append(args)
  if args[0]=='pvesh':return '[]'
  if args[:2]==['qm','status']:return 'status: stopped'
  return ''
 def patches(self,run):
  from contextlib import ExitStack
  s=ExitStack();s.enter_context(patch.object(w,'B',self.b));s.enter_context(patch.object(w,'boot',return_value='old'));s.enter_context(patch.object(w,'guests',return_value=[{'vmid':v,'status':'running'} for v in w.EXPECTED]));s.enter_context(patch.object(w,'run',side_effect=run));return s
 def test_success_graceful_and_management_last(self):
  with self.patches(self.fake):w.restart()
  shutdown=[x for x in self.calls if x[:2]==['qm','shutdown']]
  self.assertEqual([int(x[2]) for x in shutdown][-2:],[523,540])
  self.assertTrue(all(x[-2:]==['--forceStop','0'] for x in shutdown))
  self.assertEqual(self.calls[-1],['systemctl','reboot'])
 def test_failed_shutdown_aborts_and_restores(self):
  def fail(args,timeout=60):
   if args[:3]==['qm','shutdown','529']:raise RuntimeError('test')
   return self.fake(args,timeout)
  with self.patches(fail),self.assertRaises(SystemExit):w.restart()
  self.assertNotIn(['systemctl','reboot'],self.calls)
  self.assertEqual(json.loads((self.b/'host-status.json').read_text())['state'],'RESTART_ABORTED')
 def test_unexpected_guest_blocks(self):
  with self.patches(self.fake),patch.object(w,'guests',return_value=[{'vmid':999,'status':'running'}]),self.assertRaises(AssertionError):w.restart()
  self.assertFalse(self.calls)
 def test_active_job_blocks(self):
  def job(args,timeout=60):return '[{"type":"vzdump"}]'
  with self.patches(job),self.assertRaises(AssertionError):w.restart()
  self.assertFalse(self.calls)
if __name__=='__main__':unittest.main()
