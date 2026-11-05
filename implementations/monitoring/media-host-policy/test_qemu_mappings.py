import importlib.util,pathlib,unittest
s=importlib.util.spec_from_file_location('mapping_review',pathlib.Path(__file__).with_name('check_qemu_mappings.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def row(path):return '1000-2000 r-xp 0000 00:00 1 '+path+'\n'
class MappingTests(unittest.TestCase):
 def test_real_library(self):self.assertEqual(m.classify(row('/usr/lib/libexample.so (deleted)'))['distribution_code'],1)
 def test_device_mapping(self):self.assertEqual(m.classify(row('/dev/zero (deleted)'))['anonymous_device'],1)
 def test_memfd(self):self.assertEqual(m.classify(row('/memfd:guest-memory (deleted)'))['anonymous_device'],1)
 def test_unknown_file(self):self.assertEqual(m.classify(row('/srv/unclassified (deleted)'))['other_file_backed'],1)
 def test_live_file(self):self.assertEqual(sum(m.classify(row('/usr/lib/libexample.so')).values()),0)
 def test_bad_schema(self):
  with self.assertRaises(m.Stop):m.classify('not proc maps')
 def test_bad_guest_id(self):
  with self.assertRaises(m.Stop):m.collect(1)
if __name__=='__main__':unittest.main()
