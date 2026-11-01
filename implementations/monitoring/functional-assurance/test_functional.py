import datetime,json,pathlib,tempfile,time,types,unittest,urllib.error
from unittest.mock import patch
import functional_assurance as a
import functional_probe as p
class FunctionalContracts(unittest.TestCase):
 def test_freshness_rejects_invalid_and_future_clocks(self):
  for stamp in [True,None,float('nan'),float('inf'),-1,1006]:self.assertFalse(a.fresh({'available':True,'observed_at':stamp},1000,600))
  self.assertTrue(a.fresh({'available':True,'observed_at':999},1000,600))
 def test_copied_receipt_does_not_refresh_old_observation(self):self.assertFalse(a.fresh({'available':True,'observed_at':1},1000,600))
 def test_delivery_requires_matching_identity_and_complete_query(self):
  v={'available':True,'observed_at':1000,'hosts':[{'name':'TEST','delivery':{'state':'verified','source_identity_matched':True,'partial':False,'last_verified_at':990}}]};self.assertEqual(a.delivery_checks(v,1000,['TEST'])[0]['state'],'pass');v['hosts'][0]['delivery']['partial']=True;self.assertEqual(a.delivery_checks(v,1000,['TEST'])[0]['state'],'fail')
 def test_index_grace_is_pending_and_never_a_new_pass(self):
  v={'available':True,'observed_at':1000,'hosts':[{'name':'TEST','delivery':{'state':'pending','index_grace_seconds_remaining':80}}]};self.assertEqual(a.delivery_checks(v,1000,['TEST'])[0]['state'],'pending')
 def test_missing_required_source_is_not_green(self):self.assertEqual(a.delivery_checks({'available':True,'observed_at':1000,'hosts':[]},1000,['TEST'])[0]['state'],'fail')
 def test_historical_drop_count_does_not_become_current_loss(self):
  v={'available':True,'observed_at':1000,'endpoint_coverage':{'available':True,'observed_at':1000,'agents':[{'name':'TEST','status':'Active','log_collection':{'available':True,'observed_at':1000,'files':2,'interval_drops':0,'drops':500}}]},'index_coverage':{}}
  self.assertEqual(a.wazuh_checks(v,1000)[0]['state'],'pass');v['endpoint_coverage']['agents'][0]['log_collection']['interval_drops']=1;self.assertEqual(a.wazuh_checks(v,1000)[0]['state'],'fail')
 def test_old_index_activity_does_not_pass_current_ingestion(self):
  v={'available':True,'observed_at':10000,'index_coverage':{'available':True,'observed_at':10000,'agents':[{'latest':'1970-01-01T00:00:01Z'}],'sources':[]}}
  self.assertEqual(a.wazuh_checks(v,10000)[-1]['state'],'unavailable')
 def test_dns_mismatch_reports_no_observed_address(self):
  with patch.object(a.subprocess,'run',return_value=types.SimpleNamespace(returncode=0,stdout='203.0.113.9 STREAM host\n')):
   r=a.dns_check({'id':'test','name':'Test','hostname':'host','expected_ipv4':['192.0.2.1']});self.assertEqual(r['state'],'fail');self.assertNotIn('203.0.113.9',json.dumps(r))
 def test_http_cannot_pass_as_trusted_https(self):self.assertEqual(a.https_check({'id':'test','name':'Test','url':'http://example.invalid'},'/no/ca')['state'],'fail')
 def test_api_error_does_not_disclose_query_or_credentials(self):
  error=urllib.error.HTTPError('http://local/api?apikey=disposable-fixture',401,'bad',{},None);r=p.check('test','Test',lambda:(_ for _ in ()).throw(error));self.assertEqual(r['state'],'fail');self.assertNotIn('disposable-fixture',json.dumps(r))
 def test_arr_reads_active_config_but_only_returns_safe_fields(self):
  with tempfile.TemporaryDirectory() as temp:
   root=pathlib.Path(temp);(root/'sonarr').mkdir();(root/'sonarr/config.xml').write_text('<Config><ApiKey>disposable-fixture</ApiKey><Port>8989</Port><UrlBase>/sonarr</UrlBase></Config>')
   def reader(url,headers):self.assertTrue(url.endswith('/sonarr/api/v3/system/status'));self.assertEqual(headers['X-Api-Key'],'disposable-fixture');return 200,b'{"appName":"Sonarr","version":"test","unwanted":"not-forwarded"}'
   r=p.arr('sonarr',reader,root);self.assertTrue(r['application_identity_verified']);self.assertNotIn('disposable-fixture',json.dumps(r));self.assertNotIn('unwanted',r)
 def test_wrong_app_identity_is_rejected(self):
  with tempfile.TemporaryDirectory() as temp:
   root=pathlib.Path(temp);(root/'radarr').mkdir();(root/'radarr/config.xml').write_text('<Config><ApiKey>fixture</ApiKey><Port>7878</Port></Config>')
   with self.assertRaises(AssertionError):p.arr('radarr',lambda *args:(200,b'{"appName":"Other","version":"test"}'),root)
 def test_sab_root_settings_do_not_break_config_parser(self):
  with tempfile.TemporaryDirectory() as temp:
   config=pathlib.Path(temp)/'sab.ini';config.write_text('__version__ = 19\n[misc]\nport=8080\napi_key=fixture\n')
   def reader(url,headers=None):return (200,b'{"version":"test"}') if 'mode=version' in url else (200,b'{"queue":{"status":"Paused","slots":["not-forwarded"]}}')
   r=p.sab(reader,[str(config)]);self.assertTrue(r['queue_api_readable']);self.assertEqual(r['queue_state'],'Paused');self.assertNotIn('slots',r)
 def test_guest_module_import_has_no_cli_side_effect(self):
  ns={'__name__':'isolated_probe_import'};exec(compile(pathlib.Path(p.__file__).read_text(),'probe','exec'),ns);self.assertTrue(callable(ns['main']))
 def test_one_unavailable_host_does_not_discard_other_application_checks(self):
  targets=[{'name':'A','role':'media_ops'},{'name':'B','role':'plex'}]
  def collect(target):
   if target['name']=='A':raise TimeoutError()
   return {'available':True,'observed_at':time.time(),'checks':[{'id':'plex','name':'Plex','state':'pass'}]}
  with patch.object(a.functional_transport,'collect',side_effect=collect):
   rows=a.media_checks({'media_targets':targets});self.assertEqual([r['state'] for r in rows],['unavailable','pass'])
 def test_real_writer_keeps_observation_group_readable_without_world_read(self):
  with tempfile.TemporaryDirectory() as directory:
   root=pathlib.Path(directory);output=root/'current.json';value={'available':True,'observed_at':1000,'state':'healthy','checks':[]}
   with patch.object(a,'PRIVATE',root),patch.object(a,'OUTPUT',output),patch.object(a,'receipt',return_value={}),patch.object(a,'evaluate',return_value=value),patch('builtins.print'):a.main()
   self.assertEqual(output.stat().st_mode&0o777,0o640);self.assertEqual(json.loads(output.read_text()),value)
if __name__=='__main__':unittest.main()
