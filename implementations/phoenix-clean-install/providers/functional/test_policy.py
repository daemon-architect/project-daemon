import copy,pathlib,unittest
from policy import validate,dropin
class FunctionalPolicy(unittest.TestCase):
 def inputs(self):
  targets=[{'name':'MEDIA-OPS-01','role':'media_ops','address':'192.168.80.31'},{'name':'PLEX-01','role':'plex','address':'192.168.80.32'},{'name':'MEDIA-DOWNLOAD-01','role':'download','address':'192.168.80.33'}]
  t={'schema':'daemon.phoenix.functional-transport.v1','identity_file':'/root/protected/key','known_hosts_file':'/root/protected/pins','targets':targets}
  c={'root_ca':'/etc/daemon/pki/phoenix/root-ca.crt','dns':[{'id':'controller','name':'Controller','hostname':'controller.example.invalid','expected_ipv4':['192.168.80.30']}],'https':[{'id':'controller','name':'Controller','url':'https://controller.example.invalid:9400/api/v1/session','accepted_status':[200],'json_field':'authenticated','json_type':'boolean'}],'delivery_hosts':['LOG-01'],'wazuh_agent_names':['LOG-01'],'receipts':{'delivery':'/var/lib/phoenix-delivery/current.json','wazuh':'/opt/daemon/state/phoenix/infrastructure-security-current.json'},'media_targets':[{k:x[k] for k in ['name','role']} for x in targets]}
  return c,t
 def test_egress_contains_only_explicit_private_sources_and_resolver(self):
  c,t=self.inputs();peers=validate(c,t,['192.168.80.1']);self.assertEqual(set(peers),{'192.168.80.1','192.168.80.30','192.168.80.31','192.168.80.32','192.168.80.33'});self.assertNotIn('0.0.0.0',dropin(peers))
 def test_unconfigured_dropin_has_no_peer_exception(self):self.assertEqual(dropin([]),'[Service]\nIPAddressAllow=\nIPAddressDeny=\nIPAddressDeny=any\n')
 def test_unknown_hostname_cannot_escape_the_explicit_dns_scope(self):
  c,t=self.inputs();c['https'][0]['url']='https://other.example.invalid/'
  with self.assertRaises(ValueError):validate(c,t,['192.168.80.1'])
 def test_credentials_query_and_plain_http_cannot_enter_probe_urls(self):
  for url in ['http://controller.example.invalid/','https://user:fixture@controller.example.invalid/','https://controller.example.invalid/?secret=fixture']:
   c,t=self.inputs();c['https'][0]['url']=url
   with self.assertRaises(ValueError):validate(c,t,['192.168.80.1'])
 def test_empty_security_scope_is_not_an_accepted_configuration(self):
  for field in ['delivery_hosts','wazuh_agent_names']:
   c,t=self.inputs();c[field]=[]
   with self.assertRaises(ValueError):validate(c,t,['192.168.80.1'])
 def test_a_media_role_cannot_change_without_its_pinned_target(self):
  c,t=self.inputs();c['media_targets'][0]['role']='plex'
  with self.assertRaises(ValueError):validate(c,t,['192.168.80.1'])
 def test_arbitrary_receipt_paths_are_not_readable_inputs(self):
  c,t=self.inputs();c['receipts']['delivery']='/etc/shadow'
  with self.assertRaises(ValueError):validate(c,t,['192.168.80.1'])
 def test_duplicate_dns_identity_and_public_resolver_are_refused(self):
  c,t=self.inputs();c['dns']*=2
  with self.assertRaises(ValueError):validate(c,t,['192.168.80.1'])
  c,t=self.inputs()
  with self.assertRaises(ValueError):validate(c,t,['203.0.113.1'])
class CanonicalReceiptPolicy(unittest.TestCase):
 def test_legacy_api_link_is_not_accepted_as_functional_input(self):
  c,t=FunctionalPolicy().inputs();c['receipts']['delivery']='/opt/daemon/state/phoenix/coverage-remediation-current.json'
  with self.assertRaises(ValueError):validate(c,t,['192.168.80.1'])
if __name__=='__main__':unittest.main()
