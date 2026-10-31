"""Exercise actual candidate API functions without importing the live server."""
import ast,datetime,json,os,pathlib,socket,sys,tempfile,types,unittest
from evidence_time import artifact_time,observation_stale
NOW=1800000000
SERVER=pathlib.Path(os.environ.get('PHOENIX_REVIEW_SERVER',str(pathlib.Path(__file__).with_name('server_contract_excerpt.py'))))
class Clock(datetime.datetime):
 @classmethod
 def now(cls,tz=None):return cls.fromtimestamp(NOW,tz or datetime.timezone.utc)
def functions():
 tree=ast.parse(SERVER.read_text());nodes=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name in ['telemetry','health','world']];assert len(nodes)==3
 namespace={'datetime':Clock,'timezone':datetime.timezone,'json':json,'artifact_time':artifact_time,'observation_stale':observation_stale,'socket':types.SimpleNamespace(gethostname=lambda:'HOST_PLACEHOLDER'),'now':lambda:'ASSESSMENT_PLACEHOLDER','EXECUTION_ENABLED':False}
 exec(compile(ast.Module(body=nodes,type_ignores=[]),str(SERVER),'exec'),namespace);return namespace
class ActualApiTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=pathlib.Path(self.tmp.name);self.ns=functions();self.ns['STATE']=self.root
 def write(self,path,value):
  p=self.root/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(value));os.utime(p,(NOW,NOW));return p
 def test_copied_old_observation_stays_stale(self):
  self.write('fixture.json',{'observed_at':NOW-3600});_,m=self.ns['telemetry']('fixture.json',600);self.assertTrue(m['stale']);self.assertEqual(m['age_seconds'],3600)
 def test_invalid_producer_time_not_replaced_by_copy_time(self):
  self.write('fixture.json',{'observed_at':'bad'});_,m=self.ns['telemetry']('fixture.json',600);self.assertFalse(m['available'])
 def test_healthy_payload_with_invalid_time_does_not_claim_health(self):
  self.write('health/health-current.json',{'overall':'healthy','observed_at':'bad'});r=self.ns['health']();self.assertEqual(r['status'],'unknown');self.assertEqual(r['api'],'healthy')
 def test_current_health_remains_current(self):
  self.write('health/health-current.json',{'overall':'healthy','observed_at':NOW});self.assertEqual(self.ns['health']()['status'],'healthy')
 def test_future_health_is_not_reported_healthy(self):
  self.write('health/health-current.json',{'overall':'healthy','observed_at':NOW+3600});self.assertEqual(self.ns['health']()['status'],'degraded')
 def test_upstream_stale_health_is_not_reported_healthy(self):
  self.write('health/health-current.json',{'overall':'healthy','observed_at':NOW,'stale':True});self.assertEqual(self.ns['health']()['status'],'degraded')
 def test_file_mtime_is_not_infrastructure_health(self):
  self.write('health/health-current.json',{'overall':'healthy'});self.assertEqual(self.ns['health']()['status'],'unknown')
 def test_legacy_world_is_explicitly_partial(self):
  self.write('state-machine/state-current.json',{'observed_at':NOW});r=self.ns['world']();self.assertFalse(r['authoritative']);self.assertEqual(r['replacement'],'/api/v1/environment');self.assertEqual(r['model_confidence'],'legacy_partial')
 def test_stale_world_nodes_do_not_retain_healthy_state(self):
  self.write('state-machine/state-current.json',{'observed_at':NOW-3600,'nodes':{'forge-01':{'state':'healthy','health':'healthy'}}});r=self.ns['world']();self.assertTrue(all(n['state']=='unknown' for n in r['nodes']))
if __name__=='__main__':unittest.main()
