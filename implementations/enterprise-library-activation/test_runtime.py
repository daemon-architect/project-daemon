import unittest
from runtime_probe import classify_maps
from runtime_observer import notices
class RuntimeChecks(unittest.TestCase):
 def test_replaced_decoder(self):self.assertEqual(classify_maps('7f r-xp /lib/libbrotlidec.so.1.1.0 (deleted)'),['libbrotlidec.so'])
 def test_current_mapping_not_flagged(self):self.assertEqual(classify_maps('7f r-xp /lib/libbrotlidec.so.1.1.0'),[])
 def test_unrelated_deleted_mapping_not_flagged(self):self.assertEqual(classify_maps('/tmp/unrelated (deleted)'),[])
 def test_encoder_not_decoder(self):self.assertEqual(classify_maps('/lib/libbrotlienc.so.1 (deleted)'),[])
 def test_stale_is_not_clean(self):self.assertIn('stale',notices({'observed_at':1,'hosts':[]},2000)[0])
 def test_incomplete_is_not_clean(self):self.assertIn('incomplete',notices({'observed_at':100,'hosts':[{'name':'HOST','state':'incomplete'}]},101)[0])
 def test_pending_is_visible(self):self.assertIn('3 processes',notices({'observed_at':100,'hosts':[{'name':'HOST','state':'activation_required','affected_processes':3}]},101)[0])
 def test_clear_result(self):self.assertEqual(notices({'observed_at':100,'hosts':[{'name':'HOST','state':'no_replaced_target_libraries','affected_processes':0}]},101),[])
if __name__=='__main__':unittest.main()
