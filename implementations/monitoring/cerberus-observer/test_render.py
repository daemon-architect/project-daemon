import copy
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import render as r


def profile():
    return {'schema':r.SCHEMA,'management_ipv4':'192.0.2.1','tunnel_source_ipv4':'192.0.2.2',
      'tunnel_probe_ipv4':'192.0.2.3','policy_rule_uuids':['00000000-0000-4000-8000-000000000001','00000000-0000-4000-8000-000000000002'],
      'route_targets_ipv4':['192.0.2.'+str(i) for i in range(10,17)]}

class Bindings(unittest.TestCase):
    def test_exact_profile(self):self.assertEqual(r.validate(profile()),profile())
    def test_missing_extra_schema_rejected(self):
        for change in [{'schema':'unknown'},{'extra':True}]:
            p=profile();p.update(change)
            with self.assertRaises(ValueError):r.validate(p)
    def test_shell_quote_and_newline_are_not_bindings(self):
        for value in ["192.0.2.1';id",'192.0.2.1\n',True,None,123,[],{},'2001:db8::1','0.0.0.0','127.0.0.1','224.0.0.1','192.000.2.1']:
            p=profile();p['tunnel_source_ipv4']=value
            with self.subTest(value=value),self.assertRaises(ValueError):r.validate(p)
    def test_wrong_rule_count_duplicate_and_injection(self):
        for values in [[],[{},[]],['00000000-0000-4000-8000-000000000001']*2,['not-a-uuid','00000000-0000-4000-8000-000000000001']]:
            p=profile();p['policy_rule_uuids']=values
            with self.assertRaises(ValueError):r.validate(p)
    def test_wrong_route_count_or_duplicate(self):
        for values in [[],['192.0.2.1']*7,profile()['route_targets_ipv4']+['192.0.2.20']]:
            p=profile();p['route_targets_ipv4']=values
            with self.assertRaises(ValueError):r.validate(p)
    def test_placeholder_example_is_not_executable(self):
        with self.assertRaises(ValueError):r.validate(json.loads((r.BASE/'settings.example.json').read_text()))
    def test_all_twelve_substitutions_and_fixed_command_scope(self):
        s=r.render(profile()).decode();self.assertNotIn('@@',s)
        self.assertIn("'address'=>'192.0.2.1'",s);self.assertIn('ping -n -S 192.0.2.2 -c 2 -W 1000 -t 3 192.0.2.3',s)
        self.assertEqual(s.count("observed_command('/sbin/route -n get '"),1)
        self.assertIn("$policyIds=['00000000-0000-4000-8000-000000000001','00000000-0000-4000-8000-000000000002'];",s)
    def test_manifest_template_pin(self):
        m=json.loads((r.BASE/'SOURCE-MANIFEST.json').read_text());self.assertEqual(hashlib.sha256((r.BASE/'daemon-phoenix-observe.php.in').read_bytes()).hexdigest(),m['template_sha256'])
    def test_wrong_template_digest_rejected(self):
        m={'template_sha256':'0'*64}
        with patch.object(r.json,'loads',return_value=m),self.assertRaises(ValueError):r.render(profile())
    def test_changed_template_contract_rejected(self):
        data=(r.BASE/'daemon-phoenix-observe.php.in').read_bytes()+b'@@EXTRA@@'
        orig=Path.read_bytes
        with patch.object(Path,'read_bytes',lambda p: data if p.name=='daemon-phoenix-observe.php.in' else orig(p)),patch.object(r.json,'loads',return_value={'template_sha256':hashlib.sha256(data).hexdigest()}),self.assertRaises(ValueError):r.render(profile())

class Files(unittest.TestCase):
    def test_private_regular_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'profile';p.write_bytes(b'{}');p.chmod(0o600);self.assertEqual(r.protected_read(p),b'{}')
    def test_public_input_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'profile';p.write_bytes(b'{}');p.chmod(0o644)
            with self.assertRaises(ValueError):r.protected_read(p)
    def test_symlink_and_fifo_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'profile';p.write_bytes(b'{}');p.chmod(0o600);link=Path(tmp)/'link';link.symlink_to(p)
            with self.assertRaises(OSError):r.protected_read(link)
            fifo=Path(tmp)/'fifo';os.mkfifo(fifo)
            with self.assertRaises(ValueError):r.protected_read(fifo)
    def test_oversize_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'profile';p.write_bytes(b'a'*32);p.chmod(0o600)
            with self.assertRaises(ValueError):r.protected_read(p,limit=10)
    def test_output_exclusive_private_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'rendered';r.write_new(p,b'one');self.assertEqual(p.stat().st_mode&0o777,0o600)
            with self.assertRaises(FileExistsError):r.write_new(p,b'two')
            self.assertEqual(p.read_bytes(),b'one')
    def test_output_requires_private_parent(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp).chmod(0o755)
            with self.assertRaises(ValueError):r.write_new(Path(tmp)/'rendered',b'x')
    def test_new_output_cleanup_on_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'rendered'
            with patch.object(r.os,'fsync',side_effect=OSError),self.assertRaises(OSError):r.write_new(p,b'x')
            self.assertFalse(p.exists())

if __name__=='__main__':unittest.main()
