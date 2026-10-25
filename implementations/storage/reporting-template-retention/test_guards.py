import hashlib,json,unittest
from unittest.mock import patch
from prune_templates import note_allowed,validate_fallback,main,validate_variants
class Guards(unittest.TestCase):
 def setUp(self):
  self.files=[{'file':'a','size':5}]
  self.report={'verified':True,'snapshot':'snapshot','observed_at':1000,'manifest_sha256':hashlib.sha256(json.dumps(self.files,sort_keys=True).encode()).hexdigest()}
 def test_exact_names_only(self):
  self.assertTrue(note_allowed(' PLEX-R9-RECOVERY ',('PLEX-R9-RECOVERY','PLEX-01')))
  self.assertFalse(note_allowed('PLEX-R9-RECOVERY preserve this baseline',('PLEX-R9-RECOVERY','PLEX-01')))
 def test_unique_configuration_cannot_be_lost(self):
  with self.assertRaises(AssertionError):validate_variants({'old','new'},{'new'})
 def test_all_configurations_retained(self):validate_variants({'old','new'},{'old','new'})
 def test_current_manifest_passes(self):validate_fallback(self.report,'snapshot',self.files,1001)
 def test_stale_fallback_rejected(self):
  with self.assertRaises(AssertionError):validate_fallback(self.report,'snapshot',self.files,1300)
 def test_tampered_size_rejected(self):
  with self.assertRaises(AssertionError):validate_fallback(self.report,'snapshot',[{'file':'a','size':6}],1001)
 def test_other_snapshot_rejected(self):
  with self.assertRaises(AssertionError):validate_fallback(self.report,'another',self.files,1001)
 def test_failed_recovery_never_queries_or_deletes(self):
  with patch('prune_templates.get') as get:
   with self.assertRaises(AssertionError):main({'gate':{'state':'FAILED'}})
   get.assert_not_called()
if __name__=='__main__':unittest.main()
