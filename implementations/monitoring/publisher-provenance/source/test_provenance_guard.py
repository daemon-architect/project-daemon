import copy,json,os,pathlib,tempfile,time,unittest
from unittest.mock import patch
import media_provenance as m

def guard_fixture():
 match=lambda l,r:{'match':{'op':'==','left':l,'right':r}}
 account=match({'meta':{'key':'skuid'}},'@application_uids')
 prefixes=[{'prefix':{'addr':a,'len':n}} for a,n in [('127.0.0.0',8),('10.0.0.0',8),('172.16.0.0',12),('192.168.0.0',16)]]
 rules=[[account,match({'payload':{'protocol':'ip','field':'daddr'}},{'set':prefixes}),{'return':None}],[account,match({'payload':{'protocol':'ip6','field':'daddr'}},'::1'),{'return':None}],[account,match({'meta':{'key':'nfproto'}},'ipv6'),{'counter':{'packets':1,'bytes':100}},{'reject':{'type':'icmpv6','expr':'port-unreachable'}}],[match({'meta':{'key':'skuid'}},'@online_uids'),{'return':None}],[account,{'counter':{'packets':1,'bytes':100}},{'reject':{'type':'icmpx','expr':'port-unreachable'}}]]
 return {'nftables':[{'chain':{'family':'inet','table':'daemon_media_guard','name':'output','type':'filter','hook':'output','prio':-150,'policy':'accept'}},{'set':{'name':'application_uids','elem':[42]}},{'set':{'name':'online_uids','type':'uid','flags':['timeout'],'timeout':45,'elem':[{'elem':{'val':42,'expires':20000}}]}}]+[{'rule':{'chain':'output','expr':r}} for r in rules]}
class GuardTests(unittest.TestCase):
 def test_effective_protected_uid_policy(self):self.assertTrue(m.validate_guard(guard_fixture(),42))
 def test_unprotected_uid_rejected(self):
  with self.assertRaises(m.Review):m.validate_guard(guard_fixture(),0)
 def test_disabled_timeout_rejected(self):
  d=guard_fixture();d['nftables'][2]['set']['timeout']=0
  with self.assertRaises(m.Review):m.validate_guard(d,42)
 def test_missing_final_reject_rejected(self):
  d=guard_fixture();d['nftables'].pop()
  with self.assertRaises(m.Review):m.validate_guard(d,42)
 def test_changed_rule_order_rejected(self):
  d=guard_fixture();d['nftables'][-1],d['nftables'][-2]=d['nftables'][-2],d['nftables'][-1]
  with self.assertRaises(m.Review):m.validate_guard(d,42)
 def test_public_destination_bypass_rejected(self):
  d=guard_fixture();d['nftables'][3]['rule']['expr'][1]['match']['right']['set'][0]['prefix']={'addr':'0.0.0.0','len':0}
  with self.assertRaises(m.Review):m.validate_guard(d,42)
 def test_prunes_only_expired_unpinned_reference_artifacts(self):
  with tempfile.TemporaryDirectory() as tmp,patch.object(m,'ROOT',pathlib.Path(tmp)):
   cache=m.ROOT/'cache';cache.mkdir();old=cache/('a'*64+'.tar.gz');current=cache/('b'*64+'.tar.gz');old.write_bytes(b'old');current.write_bytes(b'current');old.chmod(0o600);current.chmod(0o600);stamp=time.time()-8*86400;os.utime(old,(stamp,stamp));os.utime(current,(stamp,stamp));(m.ROOT/'Sonarr-current.json').write_text(json.dumps({'publisher_sha256':'b'*64}))
   native_lstat=pathlib.Path.lstat
   def owned_lstat(path):
    data=list(native_lstat(path))
    if path in [old,current]:data[4]=0
    return os.stat_result(data)
   with patch.object(pathlib.Path,'lstat',owned_lstat):self.assertEqual(m.prune_cache(),1)
   self.assertFalse(old.exists());self.assertTrue(current.exists())
 def test_unknown_cache_objects_stop_instead_of_delete(self):
  with tempfile.TemporaryDirectory() as tmp,patch.object(m,'ROOT',pathlib.Path(tmp)):
   cache=m.ROOT/'cache';cache.mkdir();p=cache/'keep-me';p.write_text('not an artifact')
   with self.assertRaises(m.Review):m.prune_cache()
   self.assertTrue(p.exists())
if __name__=='__main__':unittest.main()
