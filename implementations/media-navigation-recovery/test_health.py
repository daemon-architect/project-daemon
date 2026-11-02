import hashlib,unittest
import navigation_health as n
class NavigationHealth(unittest.TestCase):
 def setUp(self):
  self.bodies={p:('asset:'+p).encode() for p in n.EXPECTED_PATHS};self.cfg={'hostname':'media.example.invalid','assets':{p:hashlib.sha256(v).hexdigest() for p,v in self.bodies.items()}};self.bodies['/requests/sw.js']=b"const CACHE_NAME = 'seerr-offline-requests-v6';const OFFLINE_URL='/requests/offline.html';";self.bodies['/requests/login']=b'<script src="/requests/_next/static/a.js"></script>';self.bodies['/requests/_next/static/a.js']=b'navigator.serviceWorker.register("/requests/sw.js")'
 def fetch(self,host,path,limit=0):return self.bodies[path],{'cache-control':'no-store'}
 def test_all_boundaries_and_a_known_registration_pass(self):self.assertEqual(n.assess(self.cfg,fetch=self.fetch)['state'],'healthy')
 def test_root_scoped_registration_is_a_failure(self):
  self.bodies['/requests/_next/static/a.js']=b'navigator.serviceWorker.register("/sw.js")'
  with self.assertRaisesRegex(n.CheckError,'root_registration'):n.assess(self.cfg,fetch=self.fetch)
 def test_replaced_or_cached_retirement_is_not_healthy(self):
  self.bodies['/sw.js']=b'old worker'
  with self.assertRaisesRegex(n.CheckError,'mismatch'):n.assess(self.cfg,fetch=self.fetch)
 def test_scope_worker_regression_stays_visible(self):
  self.bodies['/requests/sw.js']=b'old worker'
  with self.assertRaisesRegex(n.CheckError,'scoped_worker'):n.assess(self.cfg,fetch=self.fetch)
 def test_a_missing_registration_is_not_assumed_safe(self):
  self.bodies['/requests/_next/static/a.js']=b'no registration here'
  with self.assertRaisesRegex(n.CheckError,'not_verified'):n.assess(self.cfg,fetch=self.fetch)
 def test_asset_inventory_cannot_escape_the_app(self):
  self.bodies['/requests/login']=b'<script src="https://other.example.invalid/a.js"></script><script src="/requests/_next/static/../a.js"></script>'
  with self.assertRaisesRegex(n.CheckError,'inventory_unknown'):n.assess(self.cfg,fetch=self.fetch)
if __name__=='__main__':unittest.main()
