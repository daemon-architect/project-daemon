import unittest
from core import resolve,command,PROFILES
class SelectionTests(unittest.TestCase):
 def setUp(self):
  self.catalog={'fresh':True,'targets':[{'id':'a','name':'A','address':'192.0.2.1','environment':'Enterprise','network':'enterprise','enabled':True},{'id':'b','name':'B','address':'192.0.2.2','environment':'Enterprise','network':'media','enabled':True},{'id':'c','name':'C','address':'192.0.2.3','environment':'Sandbox','network':'sandbox','enabled':False}]}
  self.request={'kind':'selection','target':'enterprise','profile':'ports','members':['a','b']}
 def test_multiple_subnets_one_environment(self):self.assertEqual(resolve(self.request,self.catalog),['192.0.2.1','192.0.2.2'])
 def test_unknown_duplicate_or_cross_environment_rejected(self):
  for ids in [[],['a','a'],['a','c'],['missing'],['a']*65]:
   with self.assertRaises(ValueError):resolve({**self.request,'members':ids},self.catalog)
 def test_disabled_environment_rejected(self):
  with self.assertRaises(ValueError):resolve({**self.request,'target':'sandbox','members':['c']},self.catalog)
 def test_stale_rejected(self):
  self.catalog['fresh']=False
  with self.assertRaises(ValueError):resolve(self.request,self.catalog)
 def test_single_host_profiles(self):
  for profile in ['services','expanded']:
   with self.assertRaises(ValueError):resolve({**self.request,'profile':profile},self.catalog)
   self.assertEqual(resolve({**self.request,'profile':profile,'members':['a']},self.catalog),['192.0.2.1'])
 def test_new_profiles_fixed_safe_argv(self):
  for profile in ['web','administration','data','expanded']:
   argv=command(profile,['192.0.2.1'],'fixture.xml');self.assertIn('--unprivileged',argv);self.assertIn('--max-rate',argv);self.assertNotIn('--script',argv);self.assertNotIn('-sU',argv);self.assertEqual(argv[-1],'192.0.2.1')
