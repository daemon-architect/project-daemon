import pathlib,unittest,re
from datetime import datetime,timezone
SOURCE=(pathlib.Path(__file__).parent/'collect-hosts.py').read_text()
class CollectorTests(unittest.TestCase):
 def run_collector(self,members):
  calls=[]
  def get(path):
   calls.append(path)
   if path=='/nodes':return members
   if path.endswith('/status'):return {'memory':{'total':1024},'password':'excluded','pveversion':'test'}
   if path.endswith('/storage'):return [{'storage':'local','active':1,'password':'excluded'}]
   if path.endswith('/network'):return [{'iface':'bond0','active':1,'password':'excluded'}]
   raise AssertionError(path)
  ns={'get':get,'re':re,'datetime':datetime,'timezone':timezone};exec(SOURCE,ns);return ns['cluster_hosts'],calls
 def test_online_safe_fields(self):
  hosts,calls=self.run_collector([{'node':'forge-01','status':'online'},{'node':'forge-02','status':'online'}]);self.assertEqual(len(hosts),2);self.assertNotIn('password',str(hosts));self.assertIn('/nodes/forge-02/storage',calls)
 def test_offline_does_not_query_or_invent(self):
  hosts,calls=self.run_collector([{'node':'forge-02','status':'offline'}]);self.assertEqual(calls,['/nodes']);self.assertNotIn('host',hosts[0]);self.assertFalse(hosts[0]['execution_enabled'])
 def test_invalid_name_rejected(self):
  hosts,calls=self.run_collector([{'node':'../bad','status':'online'}]);self.assertEqual(hosts,[]);self.assertEqual(calls,['/nodes'])
if __name__=='__main__':unittest.main()
