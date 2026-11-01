import pathlib,sys,types,unittest
# Pure source editing tests require no router DNS package or privileged action.
try:import dns.resolver
except ImportError:
 sys.modules['dns']=types.ModuleType('dns');sys.modules['dns.resolver']=types.ModuleType('dns.resolver')
import configure_hosts as c
class HostInputs(unittest.TestCase):
 def test_urls_wildcards_ip_and_placeholders_are_refused(self):
  for value in ['https://example.invalid/','*.example.invalid','192.0.2.1','<APPROVED_LOGIN_HOST>','bad\nexample.invalid']:
   with self.assertRaises(ValueError):c.host(value)
 def test_only_the_literal_hostname_tuple_changes(self):
  source="ROOT='fixed';HOSTS=('old.example.invalid',);TTL=3600\n";new,count=c.add_hosts(source,['New.Example.Invalid']);self.assertEqual(count,2);self.assertEqual(new,"ROOT='fixed';HOSTS=('old.example.invalid', 'new.example.invalid');TTL=3600\n")
 def test_existing_hosts_are_retained_and_duplicates_removed(self):
  source="HOSTS=('old.example.invalid',)\n";new,count=c.add_hosts(source,['old.example.invalid']);self.assertEqual(count,1);self.assertIn('old.example.invalid',new)
 def test_empty_or_unfilled_source_is_not_deployable(self):
  with self.assertRaises(ValueError):c.add_hosts("HOSTS=('<APPROVED_LOGIN_HOST>',)\n",['example.invalid'])
if __name__=='__main__':unittest.main()
