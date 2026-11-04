from pathlib import Path
import json
import os
import tempfile
import unittest
from unittest.mock import patch
import install

class Placement(unittest.TestCase):
    def test_bundle_runtime_is_complete(self):
        m,s=install.sources();self.assertEqual(set(s),set(install.DESTINATIONS))
    def test_nonroot_refused_before_reads_or_writes(self):
        with patch.object(install.os,'geteuid',return_value=1000):
            with self.assertRaises(PermissionError):install.install('/','/missing')
    def test_unsafe_prefix_refused(self):
        for prefix in ['relative','/bad/../path','/bad;command']:
            with patch.object(install.os,'geteuid',return_value=0):
                with self.assertRaises(ValueError):install.install(prefix,'/missing')
    def test_source_pin_mismatch_is_refused(self):
        m=json.loads((install.BASE/'SOURCE-MANIFEST.json').read_text());m['runtime']['worker']['sha256']='0'*64
        orig=Path.read_text
        def read(p,*a,**kw):return json.dumps(m) if p==install.BASE/'SOURCE-MANIFEST.json' else orig(p,*a,**kw)
        with patch.object(Path,'read_text',read):
            with self.assertRaises(ValueError):install.sources()
    def test_partial_atomic_write_keeps_prior_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'worker';p.write_bytes(b'old')
            with patch.object(install,'protected'),patch.object(install.os,'fsync',side_effect=OSError):
                with self.assertRaises(OSError):install.write(p,b'new',0o600)
            self.assertEqual(p.read_bytes(),b'old');self.assertEqual(len(list(Path(tmp).iterdir())),1)
