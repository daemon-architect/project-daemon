"""Exercise actual patched guardian and exporter contracts with isolated files/commands."""
import ast,datetime,fcntl,json,math,pathlib,tempfile,types,unittest
from automation_outcomes import classify
NOW=1800000000
SOURCE=pathlib.Path(__file__).with_name('coverage_freshness.py')
class GuardianTests(unittest.TestCase):
 def check_case(self,security=3,failure=True,stamp=NOW,schedule=True):
  with tempfile.TemporaryDirectory() as tmp:
   root=pathlib.Path(tmp);state=root/'state';state.mkdir();issues=[{'kind':'security_finding','reason':'fixture'} for _ in range(security)]+([{'kind':'workflow_failure','reason':'fixture'}] if failure else [])
   d={'available':True,'observed_at':stamp,'hosts':[{'available':True,'state':'attention' if issues else 'healthy','issues':issues}],'issue_count':len(issues),'unavailable_hosts':0};(state/'automation-current.json').write_text(json.dumps(d));(state/'watchdog-supervision-current.json').write_text(json.dumps({'available':True,'observed_at':NOW,'state':'healthy'}))
   tree=ast.parse(SOURCE.read_text());functions=[n for n in tree.body if isinstance(n,ast.FunctionDef)];ns={'datetime':datetime,'fcntl':fcntl,'json':json,'math':math,'pathlib':pathlib,'time':types.SimpleNamespace(time=lambda:NOW),'classify':classify,'STATE':state,'PRIVATE':root/'guard','OUTPUT':state/'result.json','PAUSE':root/'pause','TARGETS':[('automation','automation-current.json','fixture-observer',600,[])],'SUPERVISION_NAME':'Watchdog supervision'}
   exec(compile(ast.Module(body=functions,type_ignores=[]),str(SOURCE),'exec'),ns)
   def command(args):
    if args[0]=='logger':return 0,''
    if 'is-enabled' in args:return 0,'enabled' if schedule else 'disabled'
    if 'show' in args:return 0,'waiting'
    return 0,'active'
   ns['command']=command;ns['main']();out=json.loads((state/'result.json').read_text());return next(r for r in out['checks'] if r['name']=='automation')
 def test_workflow_failure_keeps_fresh_findings(self):r=self.check_case();self.assertEqual(r['state'],'attention');self.assertEqual(r['finding_count'],3)
 def test_security_only_retains_findings_state(self):r=self.check_case(failure=False);self.assertEqual(r['state'],'findings');self.assertEqual(r['finding_count'],3)
 def test_workflow_only_is_still_attention(self):r=self.check_case(security=0);self.assertEqual(r['state'],'attention');self.assertEqual(r['finding_count'],0)
 def test_clean_current_observation_is_zero(self):r=self.check_case(security=0,failure=False);self.assertEqual(r['state'],'healthy');self.assertEqual(r['finding_count'],0)
 def test_expired_observation_not_promoted(self):r=self.check_case(stamp=NOW-601);self.assertEqual(r['state'],'attention');self.assertNotIn('finding_count',r)
 def test_future_observation_not_promoted(self):r=self.check_case(stamp=NOW+6);self.assertEqual(r['state'],'attention');self.assertNotIn('finding_count',r)
 def test_nonfinite_boolean_and_negative_times_not_promoted(self):
  for stamp in [float('nan'),float('inf'),True,-1,0]:
   with self.subTest(stamp=str(stamp)):r=self.check_case(stamp=stamp);self.assertEqual(r['state'],'attention');self.assertNotIn('finding_count',r)
 def test_schedule_failure_keeps_fresh_findings(self):r=self.check_case(failure=False,schedule=False);self.assertEqual(r['state'],'attention');self.assertEqual(r['finding_count'],3)
class ExportPathTests(unittest.TestCase):
 def test_simultaneous_failure_and_findings_reach_metrics(self):
  from monitoring_metrics import metrics
  from monitoring_contracts import NAMES
  row=GuardianTests().check_case();data={'available':True,'observed_at':NOW,'state':'attention','checks':[row]+[{'name':n,'state':'healthy'} for n in NAMES if n!='automation']};text='\n'.join(metrics(data));self.assertIn('daemon_monitoring_supervisor_attention 1',text);self.assertIn('daemon_monitoring_source_healthy{source="automation"} 0',text);self.assertIn('daemon_monitoring_source_findings{source="automation"} 3',text)
if __name__=='__main__':unittest.main()
