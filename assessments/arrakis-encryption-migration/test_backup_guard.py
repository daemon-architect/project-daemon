import json,sys,tempfile,types,unittest
from pathlib import Path
from unittest.mock import patch
SOURCE=Path(__file__).with_name('backup_guard.py').read_text()
class FakeClient:
 def __init__(self,available=5*1024**4,healthy=True,locked=False):self.available=available;self.healthy=healthy;self.locked=locked;self.aborted=[]
 def __enter__(self):return self
 def __exit__(self,*args):pass
 def call(self,method,*args):
  if method=='replication.query':return [{'id':2,'state':{'state':'RUNNING'}}]
  if method=='pool.query':return [{'healthy':self.healthy,'status':'ONLINE' if self.healthy else 'DEGRADED'}]
  if method=='pool.dataset.query':return [{'available':{'parsed':self.available},'encrypted':True,'locked':self.locked}]
  if method=='core.get_jobs':return [{'id':101,'state':'RUNNING','arguments':[2]},{'id':102,'state':'RUNNING','arguments':[99]},{'id':103,'state':'SUCCESS','arguments':[2]}]
  if method=='core.job_abort':self.aborted.append(args[0]);return True
  raise AssertionError(method)
class GuardTests(unittest.TestCase):
 def run_guard(self,client):
  with tempfile.TemporaryDirectory() as d:
   # Redirect only the runtime receipt; no live API, cron, or storage operations.
   source=SOURCE.replace("'/var/run/daemon-arrakis-replication-guard.json'",repr(d+'/receipt.json'))
   with patch.dict(sys.modules,{'truenas_api_client':types.SimpleNamespace(Client=lambda **kwargs:client)}),patch('syslog.syslog'):
    exec(compile(source,'backup_guard.py','exec'),{})
   return json.loads(Path(d+'/receipt.json').read_text())
 def test_healthy_never_aborts(self):
  c=FakeClient();r=self.run_guard(c);self.assertEqual(c.aborted,[]);self.assertEqual(r['state'],'healthy')
 def test_low_space_aborts_only_migration(self):
  c=FakeClient(available=1024**4);self.run_guard(c);self.assertEqual(c.aborted,[101])
 def test_unhealthy_pool_aborts_only_migration(self):
  c=FakeClient(healthy=False);self.run_guard(c);self.assertEqual(c.aborted,[101])
 def test_locked_destination_aborts_only_migration(self):
  c=FakeClient(locked=True);self.run_guard(c);self.assertEqual(c.aborted,[101])
if __name__=='__main__':unittest.main()
