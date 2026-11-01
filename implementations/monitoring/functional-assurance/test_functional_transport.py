import copy,json,pathlib,shlex,tempfile,time,types,unittest
from unittest.mock import patch
import functional_transport as t

class ExplicitTransport(unittest.TestCase):
 def config(self):
  return {'schema':'daemon.phoenix.functional-transport.v1','identity_file':'/root/protected/identity','known_hosts_file':'/root/protected/known_hosts','targets':[{'name':'MEDIA-OPS-01','role':'media_ops','address':'192.168.80.31'},{'name':'PLEX-01','role':'plex','address':'192.168.80.32'},{'name':'MEDIA-DOWNLOAD-01','role':'download','address':'192.168.80.33'}]}
 def proof(self):return {'available':True,'observed_at':999,'checks':[{'id':'plex','state':'pass','facts':{'identity_http':200,'authenticated_catalog_http':200,'catalog_readable':True,'version':'1.2.3'}}]}
 def test_unknown_transport_fields_are_refused(self):
  c=self.config();c['command']='unwanted'
  with self.assertRaises(ValueError):t.validate_config(c)
 def test_public_loopback_and_encoded_addresses_are_not_management_peers(self):
  for value in ['203.0.113.1','127.0.0.1','192.168.80.31;id','::1']:
   c=self.config();c['targets'][0]['address']=value
   with self.assertRaises(ValueError):t.validate_config(c)
 def test_duplicate_role_and_name_cannot_silently_narrow_coverage(self):
  for field in ['name','role','address']:
   c=self.config();c['targets'][1][field]=c['targets'][0][field]
   with self.assertRaises(ValueError):t.validate_config(c)
 def test_all_existing_roles_required(self):
  c=self.config();c['targets'].pop()
  with self.assertRaises(ValueError):t.validate_config(c)
 def test_only_configured_peer_and_fixed_probe_form_the_remote_command(self):
  c=self.config();argv=t.ssh_argv(c,c['targets'][1],'value="$(do-not-run)"\n');self.assertIn('IdentityAgent=none',argv);self.assertIn('ClearAllForwardings=yes',argv);self.assertIn('StrictHostKeyChecking=yes',argv);self.assertIn(c['identity_file'],argv);self.assertEqual(shlex.split(argv[-1])[:2],['python3','-c']);self.assertIn('$(do-not-run)',shlex.split(argv[-1])[2])
  with self.assertRaises(ValueError):t.ssh_argv(c,{'name':'OTHER','role':'plex','address':'192.168.80.34'},'pass')
 def test_old_future_and_non_numeric_clocks_cannot_be_fresh(self):
  for stamp in [True,0,1001,float('nan'),float('inf'),'999']:
   p=self.proof();p['observed_at']=stamp
   with self.assertRaises(ValueError):t.bounded_result(p,'plex',1000)
 def test_unknown_response_fields_and_raw_body_are_not_forwarded(self):
  p=self.proof();p['unwanted']='disposable';p['checks'][0].update(name='untrusted',detail='disposable');p['checks'][0]['facts']['raw_body']='disposable';r=t.bounded_result(p,'plex',1000);self.assertNotIn('disposable',json.dumps(r));self.assertNotIn('untrusted',json.dumps(r));self.assertEqual(r['checks'][0]['name'],'Plex identity and authenticated catalogue')
 def test_pass_without_authenticated_proof_or_version_is_refused(self):
  for key in ['authenticated_catalog_http','catalog_readable','version']:
   p=self.proof();p['checks'][0]['facts'].pop(key)
   with self.assertRaises(ValueError):t.bounded_result(p,'plex',1000)
 def test_boolean_does_not_substitute_for_http_status(self):
  p=self.proof();p['checks'][0]['facts']['identity_http']=True
  with self.assertRaises(ValueError):t.bounded_result(p,'plex',1000)
 def test_wrong_or_duplicate_application_identity_is_refused(self):
  p=self.proof();p['checks'][0]['id']='sabnzbd'
  with self.assertRaises(ValueError):t.bounded_result(p,'plex',1000)
  p=self.proof();p['checks']*=2
  with self.assertRaises(ValueError):t.bounded_result(p,'plex',1000)
 def test_unavailable_and_failed_checks_do_not_become_passes(self):
  p=self.proof();p['available']=False
  with self.assertRaises(ValueError):t.bounded_result(p,'plex',1000)
  p=self.proof();p['checks'][0]={'id':'plex','state':'unavailable','error':'not-forwarded'};r=t.bounded_result(p,'plex',1000);self.assertEqual(r['checks'][0]['state'],'unavailable');self.assertNotIn('error',r['checks'][0])
 def test_transport_failure_and_oversized_responses_are_refused(self):
  c=self.config()
  for result in [types.SimpleNamespace(returncode=255,stdout=''),types.SimpleNamespace(returncode=0,stdout='x'*131073)]:
   with patch.object(t,'load_config',return_value=c),patch.object(t,'protected_file',return_value=types.SimpleNamespace(read_text=lambda:'pass')),patch.object(t.subprocess,'run',return_value=result):
    with self.assertRaises(ValueError):t.collect(c['targets'][1])
if __name__=='__main__':unittest.main()
