import unittest
from cutover_prepare import translated
class Paths(unittest.TestCase):
    def setUp(self):
        self.rows=[{'source':'pool/data','target':'pool/encrypted/data'}, {'source':'pool/data/child','target':'pool/encrypted/data/child'}]
    def test_exact(self):self.assertEqual(translated('/mnt/pool/data',self.rows),'/mnt/pool/encrypted/data')
    def test_nested(self):self.assertEqual(translated('/mnt/pool/data/child/folder',self.rows),'/mnt/pool/encrypted/data/child/folder')
    def test_sibling_not_rewritten(self):self.assertIsNone(translated('/mnt/pool/database',self.rows))
    def test_unrelated_not_rewritten(self):self.assertIsNone(translated('/var/empty',self.rows))
    def test_deepest_mapping_wins(self):
        self.rows[1]['target']='pool/alternate'
        self.assertEqual(translated('/mnt/pool/data/child/folder',self.rows),'/mnt/pool/alternate/folder')
if __name__=='__main__':unittest.main()
