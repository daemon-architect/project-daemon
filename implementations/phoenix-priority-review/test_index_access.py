import tempfile,pathlib,json,os,sqlite3,stat,unittest
from indexer import update
class AccessTests(unittest.TestCase):
 def test_refresh_preserves_reader_and_bounded_index(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d);src=p/'events';db=p/'index.sqlite';status=p/'status.json'
   src.write_text(json.dumps({'event_type':'argus-security-detection','event_id':'test-1','timestamp':'example','message':'excluded'})+'\n')
   for _ in range(2):
    r=update(src,db,status,reader_gid=os.getgid());self.assertEqual(r['indexed_records'],1)
    for f in [db,status]:
     self.assertEqual(f.stat().st_gid,os.getgid());self.assertEqual(stat.S_IMODE(f.stat().st_mode),0o640)
    with sqlite3.connect('file:'+str(db)+'?mode=ro',uri=True) as c:
     self.assertEqual(c.execute('pragma journal_mode').fetchone()[0],'delete')
     self.assertNotIn('excluded',c.execute('select body from events').fetchone()[0])
if __name__=='__main__':unittest.main()
