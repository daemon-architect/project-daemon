import unittest,tempfile,pathlib,json,io
from retention import execute,INDICES
class Fake:
 def __init__(self,rows):self.rows=iter(rows);self.calls=[]
 def open(self,request,timeout):
  self.calls.append(request);v=next(self.rows)
  if isinstance(v,Exception):raise v
  return io.BytesIO(json.dumps(v).encode())
CFG={'models':[{'id':'fixture_a','result_index':INDICES[0]},{'id':'fixture_b','result_index':INDICES[1]}]}
class RetentionFailureTests(unittest.TestCase):
 def test_failure_replaces_old_success(self):
  with tempfile.TemporaryDirectory() as td:
   p=pathlib.Path(td);(p/'current.json').write_text(json.dumps({'available':True,'observed_at':1,'deleted':99}))
   result=execute(CFG,Fake([TimeoutError()]),{},p,now=1000);saved=json.loads((p/'current.json').read_text());self.assertFalse(result['available']);self.assertFalse(saved['available']);self.assertEqual(saved['observed_at'],1000);self.assertNotEqual(saved['deleted'],99)
 def test_partial_deletion_is_preserved_but_not_success(self):
  with tempfile.TemporaryDirectory() as td:
   r=execute(CFG,Fake([{'deleted':2,'failures':[]},TimeoutError()]),{},pathlib.Path(td),now=1000);self.assertFalse(r['available']);self.assertEqual(r['deleted'],2);self.assertEqual(len(r['sources']),1)
 def test_arbitrary_source_rejected_without_request(self):
  with tempfile.TemporaryDirectory() as td:
   api=Fake([]);cfg={'models':[{'id':'fixture_a','result_index':'wazuh-alerts-4.x-*'},CFG['models'][1]]};r=execute(cfg,api,{},pathlib.Path(td));self.assertFalse(r['available']);self.assertFalse(api.calls)
 def test_server_partial_failure_not_reported_clean(self):
  with tempfile.TemporaryDirectory() as td:
   r=execute(CFG,Fake([{'deleted':0,'failures':[{'cause':'fixture'}]}]),{},pathlib.Path(td));self.assertFalse(r['available']);self.assertEqual(r['deleted'],0)

class ScheduleEvidenceTests(unittest.TestCase):
 def run_guard(self,result,enabled):
  import textwrap,types
  from unittest.mock import patch
  from integrate_receiver import RUNTIME_GUARD
  output='Id=daemon-wazuh-anomaly-retention.service\nResult='+result+'\nActiveState=inactive\n\nId=daemon-wazuh-anomaly-retention.timer\nUnitFileState='+('enabled' if enabled else 'disabled')+'\nActiveState='+('active' if enabled else 'inactive')+'\n'
  namespace={'_daemon_retention':{'available':True}}
  with patch('subprocess.run',return_value=types.SimpleNamespace(returncode=0,stdout=output)):exec(compile(textwrap.dedent(RUNTIME_GUARD),'published-runtime-guard','exec'),namespace)
  return namespace['_daemon_retention']
 def test_failed_unit_overrides_recent_success(self):
  r=self.run_guard('exit-code',True);self.assertFalse(r['available']);self.assertEqual(r['last_attempt_result'],'exit-code')
 def test_disabled_timer_overrides_recent_success(self):
  r=self.run_guard('success',False);self.assertFalse(r['available']);self.assertFalse(r['schedule_enabled'])

if __name__=='__main__':unittest.main()
