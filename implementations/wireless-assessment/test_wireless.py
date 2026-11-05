import unittest,tempfile,json,time,sqlite3
from pathlib import Path
from wireless import ingest,lookup,current,save_assessment,assessments,extend_catalog,checked
from core import resolve
class EvidenceTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.p=Path(self.tmp.name);self.h=self.p/'history';self.s=self.p/'state';self.r=self.p/'reviews';self.now=2000000000.;self.a='00:11:22:33:44:55';self.b='02:11:22:33:44:66';self.ip='192.168.2.10'
 def data(self,mac=None):return {'available':True,'observed_at':self.now,'cidr':'192.168.2.0/24','interface_id':'opt1','arp':[{'ip':self.ip,'mac':mac or self.a}],'leases':[{'ip':self.ip,'mac':mac or self.a,'start':self.now-100,'end':self.now+100,'state':'active','hostname':'example-device'}],'reservations':[],'dns':[]}
 def ingest(self,d=None):return ingest(d or self.data(),self.h,self.s,self.now)
 def test_correlated_binding(self):
  self.ingest();e=lookup(self.ip,self.now,self.h,self.now);self.assertEqual(e['identity'],'corroborated_binding')
 def test_dhcp_historical_not_current_owner(self):
  d=self.data();d['leases'][0]['end']=self.now-10;d['arp']=[];self.ingest(d);self.assertEqual(lookup(self.ip,self.now-50,self.h,self.now)['identity'],'single_source_binding');self.assertEqual(lookup(self.ip,self.now,self.h,self.now)['identity'],'unverified')
 def test_conflicting_lease_not_merged(self):
  d=self.data();d['leases'].append({**d['leases'][0],'mac':self.b});self.ingest(d);self.assertEqual(lookup(self.ip,self.now,self.h,self.now)['identity'],'conflicting')
 def test_arp_no_backdating(self):
  self.ingest();self.assertNotIn('arp',lookup(self.ip,self.now-50,self.h,self.now)['candidates'][0]['sources'])
 def test_arp_gap_expires(self):
  d=self.data();d['leases']=[];self.ingest(d);self.assertEqual(lookup(self.ip,self.now+95,self.h,self.now+95)['identity'],'unverified')
 def test_stale_source_rejected(self):
  with self.assertRaises(ValueError):ingest(self.data(),self.h,self.s,self.now+181)
 def test_public_scope_rejected(self):
  d=self.data();d['cidr']='8.8.8.0/24'
  with self.assertRaises(ValueError):self.ingest(d)
 def test_outside_and_invalid_mac_dropped(self):
  d=self.data();d['arp']=[{'ip':'192.168.80.1','mac':self.a},{'ip':self.ip,'mac':'not-a-mac'}];self.assertEqual(checked(d,self.now)['arp'],[])
 def test_random_mac_marked(self):
  self.ingest(self.data(self.b));self.assertTrue(lookup(self.ip,self.now,self.h,self.now)['candidates'][0]['locally_administered'])
 def test_reserved_only_is_configuration(self):
  d=self.data();d['arp']=[];d['leases']=[];d['reservations']=[{'ip':self.ip,'mac':self.a,'hostname':'reserved'}];v=self.ingest(d);self.assertEqual(v['devices'][0]['binding']['identity'],'unverified')
 def job(self):return {'id':'a'*32,'state':'completed','execution':{'launched':True},'addresses':[self.ip]}
 def review(self):return {'job_id':'a'*32,'ip':self.ip,'status':'investigate','device_name':'Example','category':'iot','notes':'Open service requires review','expected_revision':0}
 def test_review_and_audit(self):
  row=save_assessment(self.review(),self.job(),self.r,self.now);self.assertEqual(row['revision'],1);self.assertEqual(len(assessments('a'*32,self.r)),1)
  with sqlite3.connect(self.r) as db:self.assertEqual(db.execute('SELECT count(*) FROM review_audit').fetchone()[0],1)
 def test_review_conflict(self):
  save_assessment(self.review(),self.job(),self.r,self.now)
  with self.assertRaises(ValueError):save_assessment(self.review(),self.job(),self.r,self.now)
 def test_review_cannot_invent_target(self):
  v=self.review();v['ip']='192.168.80.1'
  with self.assertRaises(ValueError):save_assessment(v,self.job(),self.r,self.now)
 def test_review_cannot_assess_unexecuted(self):
  j=self.job();j['execution']['launched']=False
  with self.assertRaises(ValueError):save_assessment(self.review(),j,self.r,self.now)
 def cat(self):return {'fresh':True,'targets':[{'id':'wifi@'+self.ip,'address':self.ip,'environment':'wireless','network':'wifi','enabled':True}],'networks':[{'id':'wifi','cidr':'192.168.2.0/24','environment':'wireless','enabled':True,'identity_fresh':True}]}
 def test_subnet_discovery_exact_scope(self):
  a=resolve({'kind':'subnet','target':'wifi','profile':'discovery'},self.cat());self.assertEqual(len(a),254);self.assertNotIn('192.168.2.0',a)
 def test_subnet_rejects_scripts(self):
  with self.assertRaises(ValueError):resolve({'kind':'subnet','target':'wifi','profile':'vulnerabilities'},self.cat())
 def test_subnet_rejects_stale(self):
  c=self.cat();c['networks'][0]['identity_fresh']=False
  with self.assertRaises(ValueError):resolve({'kind':'subnet','target':'wifi','profile':'discovery'},c)
 def test_wifi_rejects_nse(self):
  with self.assertRaises(ValueError):resolve({'kind':'device','target':'wifi@'+self.ip,'profile':'vulnerabilities'},self.cat())
 def test_wifi_ports_allowed(self):self.assertEqual(resolve({'kind':'device','target':'wifi@'+self.ip,'profile':'ports'},self.cat()),[self.ip])
if __name__=='__main__':unittest.main()
