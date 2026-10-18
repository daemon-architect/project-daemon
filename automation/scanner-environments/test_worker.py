import unittest,tempfile,json,time
from pathlib import Path
from unittest.mock import patch
import worker
class WorkerTests(unittest.TestCase):
 def run_job(self,cancel=False,interrupted=False,changed=False):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp)
   for n in ['requests','results','scratch','cancel']:(root/n).mkdir()
   ident='a'*32
   job={'id':ident,'requested_at':time.time(),'actor':'fixture','request':{'kind':'device','target':'fixture','profile':'ports'},'addresses':['192.168.80.20']}
   (root/'requests'/(ident+'.json')).write_text(json.dumps(job))
   if cancel:(root/'cancel'/ident).touch()
   if interrupted:(root/'results'/(ident+'.json')).write_text(json.dumps({'state':'running'}))
   with patch.object(worker,'ROOT',root),patch.object(worker,'resolve',return_value=['192.168.80.21' if changed else '192.168.80.20']),patch.object(worker.subprocess,'Popen') as launch:
    worker.main();launch.assert_not_called()
   result=json.loads((root/'results'/(ident+'.json')).read_text())
   self.assertFalse((root/'requests'/(ident+'.json')).exists());self.assertTrue((root/'audit.jsonl').exists())
   return result
 def test_queued_cancel_prevents_execution(self):self.assertEqual(self.run_job(cancel=True)['state'],'cancelled')
 def test_interrupted_attempt_not_retried(self):self.assertEqual(self.run_job(interrupted=True)['state'],'failed')
 def test_membership_change_prevents_execution(self):self.assertEqual(self.run_job(changed=True)['state'],'failed')
 def test_running_cancel_only_signals_own_process_group(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp)
   for n in ['requests','results','scratch','cancel']:(root/n).mkdir()
   ident='b'*32;job={'id':ident,'requested_at':time.time(),'actor':'fixture','request':{'kind':'device','target':'fixture','profile':'ports'},'addresses':['192.0.2.1']};(root/'requests'/(ident+'.json')).write_text(json.dumps(job))
   from unittest.mock import MagicMock
   proc=MagicMock();proc.pid=12345;proc.poll.side_effect=[None,0]
   def launch(*args,**kwargs):
    self.assertTrue(kwargs['start_new_session']);(root/'cancel'/ident).touch();return proc
   with patch.object(worker,'ROOT',root),patch.object(worker,'resolve',return_value=['192.0.2.1']),patch.object(worker.subprocess,'Popen',side_effect=launch),patch.object(worker.os,'killpg') as kill:
    worker.main();kill.assert_called_once_with(12345,worker.signal.SIGTERM)
   d=json.loads((root/'results'/(ident+'.json')).read_text());self.assertEqual(d['state'],'cancelled');self.assertTrue(d['execution']['launched']);self.assertEqual(d['execution']['argv'][0],'/usr/bin/nmap');self.assertIn('--unprivileged',d['execution']['command']);self.assertTrue((root/'audit.jsonl').exists());self.assertFalse((root/'cancel'/ident).exists())
if __name__=='__main__':unittest.main()
