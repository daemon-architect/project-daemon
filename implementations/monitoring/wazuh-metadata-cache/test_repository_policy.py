import importlib.util
from pathlib import Path
import tempfile
import unittest

spec=importlib.util.spec_from_file_location('repository_policy',Path(__file__).with_name('repository_policy.py'))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
BASE='''# preserve vendor defaults and commented fallback
[baseos]
name=Rocky Linux $releasever - BaseOS
mirrorlist=https://mirrors.rockylinux.org/mirrorlist?arch=$basearch&repo=BaseOS-$releasever$rltype
#baseurl=http://dl.rockylinux.org/$contentdir/$releasever/BaseOS/$basearch/os/
gpgcheck=1
enabled=1
[unrelated]
baseurl=https://example.invalid/repository
enabled=1
'''
class PolicyTests(unittest.TestCase):
 def test_selected_https_preserves_variables_comments_and_other_repos(self):
  text,repos=m.secure_text(BASE);self.assertEqual(repos,['baseos']);self.assertIn('$releasever$rltype&protocol=https',text);self.assertIn('#baseurl=http://dl.rockylinux.org',text);self.assertIn('[unrelated]\nbaseurl=https://example.invalid/repository\nenabled=1',text)
 def test_idempotent(self):
  text,_=m.secure_text(BASE);self.assertEqual(m.secure_text(text)[0],text)
 def test_signature_disabled_refused(self):
  with self.assertRaises(ValueError):m.secure_text(BASE.replace('gpgcheck=1','gpgcheck=0'))
 def test_foreign_source_refused(self):
  with self.assertRaises(ValueError):m.secure_text(BASE.replace('mirrors.rockylinux.org','example.invalid'))
 def test_plaintext_selector_refused(self):
  with self.assertRaises(ValueError):m.secure_text(BASE.replace('mirrorlist=https','mirrorlist=http'))
 def test_credential_refused(self):
  with self.assertRaises(ValueError):m.secure_text(BASE.replace('https://mirrors','https://user:placeholder@mirrors'))
 def test_disabled_preserved(self):
  text=BASE.replace('enabled=1','enabled=0');self.assertEqual(m.secure_text(text),(text,[]))
 def test_duplicate_section_refused(self):
  with self.assertRaises(Exception):m.secure_text(BASE+'\n[baseos]\ngpgcheck=1\n')
 def test_extra_parameter_refused(self):
  with self.assertRaises(ValueError):m.secure_text(BASE.replace('&repo=', '&extra=x&repo='))
 def test_multiple_protocols_normalized(self):
  text,_=m.secure_text(BASE.replace('$rltype','$rltype&protocol=http&protocol=https'));self.assertEqual(text.count('protocol='),1)
 def test_dropin_bounded_and_no_install(self):
  text=Path(__file__).with_name('cache-bounds.conf').read_text();self.assertIn('TimeoutStartSec=360',text);self.assertIn('StartLimitBurst=3',text);self.assertIn('skip_if_unavailable=False',text);self.assertNotIn('sslverify=0',text);self.assertNotIn('dnf upgrade',text)

if __name__=='__main__':unittest.main()
