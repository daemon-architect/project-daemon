import hashlib,unittest
from template_scope import select_template,UnreviewedFallback
OLD='reviewed TLS-only template';NEW='new TCP behavior';COMMIT='a'*40

def validate(name,value):
    if value!=OLD:raise AssertionError('Protocol outside reviewed scope')
def review():return {'commit':COMMIT,'files':[{'name':'deprecated-tls.yaml','sha256':hashlib.sha256(OLD.encode()).hexdigest()}]}
class ScopeTests(unittest.TestCase):
    def test_compatible_updates_do_not_require_a_fallback(self):
        text,state=select_template('deprecated-tls',OLD,None,{},validate)
        self.assertEqual(text,OLD);self.assertFalse(state['retained'])
    def test_scope_change_retains_exact_reviewed_source(self):
        text,state=select_template('deprecated-tls',NEW,OLD,review(),validate)
        self.assertEqual(text,OLD);self.assertTrue(state['retained']);self.assertEqual(state['source_commit'],COMMIT)
    def test_changed_fallback_is_rejected(self):
        with self.assertRaises(UnreviewedFallback):select_template('deprecated-tls',NEW,OLD+'tampered',review(),validate)
    def test_missing_or_duplicate_provenance_is_rejected(self):
        for r in [{},{'files':review()['files']*2}]:
            with self.subTest(value=r),self.assertRaises(UnreviewedFallback):select_template('deprecated-tls',NEW,OLD,r,validate)
    def test_invalid_previous_scope_is_not_grandfathered(self):
        r=review();r['files'][0]['sha256']=hashlib.sha256(NEW.encode()).hexdigest()
        with self.assertRaises(AssertionError):select_template('deprecated-tls',NEW,NEW,r,validate)
    def test_fallback_keeps_its_original_revision(self):
        r=review();r['files'][0]['source_commit']='b'*40
        _,state=select_template('deprecated-tls',NEW,OLD,r,validate)
        self.assertEqual(state['source_commit'],'b'*40)
    def test_unknown_source_revision_is_rejected(self):
        r=review();r['commit']='unknown'
        with self.assertRaises(UnreviewedFallback):select_template('deprecated-tls',NEW,OLD,r,validate)
if __name__=='__main__':unittest.main()
