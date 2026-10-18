import json,sys,tempfile,types,unittest
from pathlib import Path
from unittest.mock import patch
SOURCE=Path(__file__).with_name('backup_guard.py').read_text()
class FakeClient:
 def __init__(self,available=5*1024**4,healthy=True,locked=False,tasks=None):self.tasks=tasks or [{'id':2,'state':{'state':'RUNNING'}}];self.available=available;self.healthy=healthy;self.locked=locked;self.aborted=[]
 def __enter__(self):return self
 def __exit__(self,*args):pass
 def call(self,method,*args):
  if method=='replication.query':return self.tasks
  if method=='pool.query':return [{'healthy':self.healthy,'status':'ONLINE' if self.healthy else 'DEGRADED'}]
  if method=='pool.dataset.query':return [{'available':{'parsed':self.available},'encrypted':True,'locked':self.locked}]
  if method=='core.get_jobs':return [{'id':101,'state':'RUNNING','arguments':[2]},{'id':102,'state':'RUNNING','arguments':[99]},{'id':103,'state':'SUCCESS','arguments':[2]}]
  if method=='replication.update':self.aborted.append(args[0]);return True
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
  c=FakeClient(available=1024**4);self.run_guard(c);self.assertEqual(c.aborted,[2])
 def test_unhealthy_pool_aborts_only_migration(self):
  c=FakeClient(healthy=False);self.run_guard(c);self.assertEqual(c.aborted,[2])
 def test_locked_destination_aborts_only_migration(self):
  c=FakeClient(locked=True);self.run_guard(c);self.assertEqual(c.aborted,[2])
 def test_all_migration_tasks_disabled_for_unsafe_destination(self):
  c=FakeClient(available=1024**4,tasks=[{'id':i,'state':{'state':'RUNNING'}} for i in range(2,10)])
  self.run_guard(c);self.assertEqual(c.aborted,list(range(2,10)))
 def test_failed_sibling_alerts_without_stopping_healthy_tasks(self):
  c=FakeClient(tasks=[{'id':2,'state':{'state':'RUNNING'}},{'id':3,'state':{'state':'ERROR'}}])
  r=self.run_guard(c);self.assertEqual(c.aborted,[]);self.assertIn('replication_failed_or_blocked',r['reasons'])
class ReceiverScopeTests(unittest.TestCase):
 def test_exact_scope_and_resumable_required(self):
  import ast,os
  tree=ast.parse(SOURCE);f=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='receiver_matches')
  namespace={'os':os,'DATASET':'caladan/enterprise/arrakis-recovery'}
  exec(compile(ast.Module(body=[f],type_ignores=[]),'receiver_scope','exec'),namespace)
  check=namespace['receiver_matches'];target='caladan/enterprise/arrakis-recovery/production/BACKUP'
  self.assertTrue(check(['zfs','receive','-s',target]))
  self.assertFalse(check(['zfs','receive',target]))
  self.assertFalse(check(['zfs','receive','-s','other/pool']))
  self.assertFalse(check(['python3','receive','-s',target]))
if __name__=='__main__':unittest.main()
