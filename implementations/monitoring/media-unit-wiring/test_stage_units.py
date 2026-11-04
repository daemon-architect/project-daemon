import copy,hashlib,json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import stage_units as s

class Staging(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.src=self.root/'implementations/example/one.service';self.src.parent.mkdir(parents=True);self.src.write_text('[Service]\nExecStart=/bin/true\n');self.patch=patch.object(s,'ROOT',self.root);self.patch.start()
  row={'target':'/etc/systemd/system/one.service','source':'implementations/example/one.service','source_sha256':hashlib.sha256(self.src.read_bytes()).hexdigest(),'observed_native_sha256':hashlib.sha256(self.src.read_bytes()).hexdigest(),'mode':'0644','vendor_managed_reference_only':False,'binding_keys':[]}
  self.bundle={'schema':'daemon.media-unit-wiring.v1','recorded_source_reference':'a'*40,'roles':{'plex':{'units':[row]}}};self.profile={'schema':'daemon.media-unit-bindings.v1','roles':{'plex':{}}}
 def tearDown(self):self.patch.stop();self.tmp.cleanup()
 def test_owned_stage_has_exact_units_and_no_service_actions(self):
  out=self.root/'out';result=s.stage(self.bundle,'plex',self.profile,out);self.assertEqual((out/'root/etc/systemd/system/one.service').read_bytes(),self.src.read_bytes());self.assertEqual(result['site_files'],1);self.assertEqual(result['service_actions_submitted'],0);self.assertEqual(out.stat().st_mode&0o777,0o700)
 def test_existing_output_not_overwritten(self):
  out=self.root/'out';out.mkdir();(out/'keep').write_text('kept')
  with self.assertRaises(ValueError):s.stage(self.bundle,'plex',self.profile,out)
  self.assertEqual((out/'keep').read_text(),'kept')
 def test_wrong_source_hash_stops_before_any_output(self):
  self.bundle['roles']['plex']['units'][0]['source_sha256']='0'*64;out=self.root/'out'
  with self.assertRaises(ValueError):s.stage(self.bundle,'plex',self.profile,out)
  self.assertFalse(out.exists())
 def test_source_and_target_traversal_refused(self):
  for key,value in [('source','implementations/../secret'),('target','/etc/systemd/system/../outside.service')]:
   b=copy.deepcopy(self.bundle);b['roles']['plex']['units'][0][key]=value
   with self.assertRaises(ValueError):s.plan(b,'plex',self.profile)
 def test_source_symlink_refused(self):
  self.src.unlink();self.src.symlink_to('/etc/passwd')
  with self.assertRaises(ValueError):s.plan(self.bundle,'plex',self.profile)
 def test_duplicate_targets_refused(self):
  self.bundle['roles']['plex']['units']*=2
  with self.assertRaises(ValueError):s.plan(self.bundle,'plex',self.profile)
 def test_vendor_units_remain_reference_only(self):
  self.bundle['roles']['plex']['units'][0]['vendor_managed_reference_only']=True;rows,count=s.plan(self.bundle,'plex',self.profile);self.assertEqual(rows,[]);self.assertEqual(count,1)
 def test_unknown_role_or_bindings_refused(self):
  with self.assertRaises(ValueError):s.plan(self.bundle,'unknown',self.profile)
  self.profile['roles']['plex']['unexpected']='192.0.2.1'
  with self.assertRaises(ValueError):s.plan(self.bundle,'plex',self.profile)
 def test_address_placeholder_injection_and_bad_address_refused(self):
  for value in ['<ADDRESS>','192.0.2.1;id','0.0.0.0','::1','127.0.0.1',True]:
   with self.assertRaises(ValueError):s.bindings({'schema':'daemon.media-unit-bindings.v1','roles':{'plex':{'SITE_ADDRESS_1':value}}},'plex',{'SITE_ADDRESS_1'})
 def test_known_binding_renders_without_printing_values(self):
  self.src.write_text('[Service]\nExecStart=/bin/echo @@SITE_ADDRESS_1@@\n');row=self.bundle['roles']['plex']['units'][0];row['source_sha256']=hashlib.sha256(self.src.read_bytes()).hexdigest();row['binding_keys']=['SITE_ADDRESS_1'];self.profile['roles']['plex']={'SITE_ADDRESS_1':'192.0.2.1'};rows,_=s.plan(self.bundle,'plex',self.profile);self.assertIn(b'192.0.2.1',rows[0]['data']);self.assertNotIn('192.0.2.1',json.dumps({k:v for k,v in rows[0].items() if k!='data'}))
 def test_public_or_symlink_bindings_refused(self):
  p=self.root/'bindings';p.write_text('{}');p.chmod(0o644)
  with self.assertRaises(ValueError):s.private_json(p)
  link=self.root/'link';link.symlink_to(p)
  with self.assertRaises(ValueError):s.private_json(link)
 def test_unsafe_mode_or_partial_failure_refused(self):
  self.bundle['roles']['plex']['units'][0]['mode']='0666'
  with self.assertRaises(ValueError):s.plan(self.bundle,'plex',self.profile)
  self.bundle['roles']['plex']['units'][0]['mode']='0644'
  with patch.object(Path,'chmod',side_effect=OSError),self.assertRaises(OSError):s.stage(self.bundle,'plex',self.profile,self.root/'out')
  self.assertFalse((self.root/'out').exists())


class ActualBundleReferences(unittest.TestCase):
 def test_complete_checkout_resolves_every_role_source_and_hash(self):
  manifest=json.loads((s.BASE/'SOURCE-MANIFEST.json').read_text())
  for name,digest in manifest['files'].items():self.assertEqual(hashlib.sha256((s.BASE/name).read_bytes()).hexdigest(),digest)
  bundle=json.loads((s.BASE/'BUNDLE.json').read_text())
  expected={'plex':15,'media-ops':52,'media-download':34}
  profile={'schema':'daemon.media-unit-bindings.v1','roles':{role:{key:'192.0.2.1' for key in {k for row in info['units'] for k in row['binding_keys']}} for role,info in bundle['roles'].items()}}
  for role,count in expected.items():
   with self.subTest(role=role):
    rows,vendor=s.plan(bundle,role,profile);self.assertEqual(len(rows),count);self.assertEqual(vendor,2)

if __name__=='__main__':unittest.main()
