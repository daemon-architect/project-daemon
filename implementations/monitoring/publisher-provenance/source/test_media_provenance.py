import copy,hashlib,io,json,pathlib,tarfile,tempfile,unittest
import media_provenance as m
B=pathlib.Path(__file__).parent

class ProvenanceTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=pathlib.Path(self.tmp.name)
 def bundle(self,entries):
  p=self.root/'reference.tar.gz'
  with tarfile.open(p,'w:gz') as archive:
   for name,content,kind in entries:
    t=tarfile.TarInfo(name);t.type=kind;t.size=len(content) if kind==tarfile.REGTYPE else 0
    if kind==tarfile.SYMTYPE:t.linkname='/etc/passwd'
    archive.addfile(t,io.BytesIO(content) if t.size else None)
  return p
 def test_regular_bundle_hashes_without_extraction(self):
  p=self.bundle([('Sonarr/file',b'good',tarfile.REGTYPE)]);self.assertEqual(m.archive_manifest(p,'Sonarr'),{'file':hashlib.sha256(b'good').hexdigest()});self.assertFalse((self.root/'Sonarr').exists())
 def test_traversal_and_absolute_paths_rejected(self):
  for name in ['Sonarr/../outside','/Sonarr/file','Sonarr/./file','Sonarr/a\\b','Other/file']:
   with self.subTest(name=name),self.assertRaises(m.Review):m.archive_manifest(self.bundle([(name,b'x',tarfile.REGTYPE)]),'Sonarr')
 def test_symlinks_rejected(self):
  with self.assertRaises(m.Review):m.archive_manifest(self.bundle([('Sonarr/link',b'',tarfile.SYMTYPE)]),'Sonarr')
 def test_duplicate_paths_rejected(self):
  with self.assertRaises(m.Review):m.archive_manifest(self.bundle([('Sonarr/file',b'x',tarfile.REGTYPE)]*2),'Sonarr')
 def test_empty_archive_rejected(self):
  with self.assertRaises(m.Review):m.archive_manifest(self.bundle([]),'Sonarr')
 def test_expansion_limit_rejected(self):
  old=m.MAX_EXPANDED;m.MAX_EXPANDED=1
  try:
   with self.assertRaises(m.Review):m.archive_manifest(self.bundle([('Sonarr/file',b'ab',tarfile.REGTYPE)]),'Sonarr')
  finally:m.MAX_EXPANDED=old
 def test_matches_differences_missing_and_extras_remain_distinct(self):
  p=self.root/'installed';p.mkdir();(p/'match').write_bytes(b'ok');(p/'changed').write_bytes(b'bad');(p/'extra').write_bytes(b'other');h=hashlib.sha256(b'ok').hexdigest();counts,_=m.compare(p,{'match':h,'changed':h,'absent':h});self.assertEqual(counts,{'matches':1,'different':1,'missing':1,'unreadable':0,'unexpected':1})
 def test_final_symlink_never_matches(self):
  p=self.root/'installed';p.mkdir();(self.root/'outside').write_bytes(b'ok');(p/'file').symlink_to(self.root/'outside');counts,_=m.compare(p,{'file':hashlib.sha256(b'ok').hexdigest()});self.assertEqual(counts['matches'],0);self.assertEqual(counts['unreadable'],1)
 def test_parent_symlink_never_matches(self):
  p=self.root/'installed';p.mkdir();other=self.root/'outside';other.mkdir();(other/'file').write_bytes(b'ok');(p/'sub').symlink_to(other);counts,_=m.compare(p,{'sub/file':hashlib.sha256(b'ok').hexdigest()});self.assertEqual(counts['matches'],0);self.assertEqual(counts['unreadable'],1)
 def release(self):
  name='Sonarr.main.4.0.20.3014.linux-x64.tar.gz';return {'tag_name':'v4.0.20.3014','draft':False,'prerelease':False,'assets':[{'name':name,'digest':'sha256:'+'a'*64,'size':100,'browser_download_url':'https://github.com/Sonarr/Sonarr/releases/download/v4.0.20.3014/'+name}]}
 def test_exact_publisher_asset_required(self):self.assertEqual(m.release_asset('Sonarr','4.0.20.3014',self.release())[:2],('a'*64,100))
 def test_wrong_version_and_prerelease_rejected(self):
  for key,value in [('tag_name','v4.0.0.0'),('draft',True),('prerelease',True)]:
   d=self.release();d[key]=value
   with self.subTest(key=key),self.assertRaises(m.Review):m.release_asset('Sonarr','4.0.20.3014',d)
 def test_digest_endpoint_size_and_duplicate_asset_rejected(self):
  for key,value in [('digest',None),('browser_download_url','https://example.invalid/asset'),('size',True),('size',m.MAX_ARCHIVE+1)]:
   d=self.release();d['assets'][0][key]=value
   with self.subTest(key=key),self.assertRaises(m.Review):m.release_asset('Sonarr','4.0.20.3014',d)
  d=self.release();d['assets']*=2
  with self.assertRaises(m.Review):m.release_asset('Sonarr','4.0.20.3014',d)

if __name__=='__main__':unittest.main()
