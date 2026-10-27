"""Root-reviewed, version- and archive-bound build inputs. Never accepts arbitrary overlays."""
import hashlib,json,os,pathlib,re,stat
ROOT=pathlib.Path('/etc/daemon/seerr-update-overlays')
TRUSTED_UID=0
FILES={'package.json','pnpm-lock.yaml','.pnpmfile.cjs','candidate-compat.cjs'}
def sha(data):return hashlib.sha256(data).hexdigest()
def read_regular(path):
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
 with os.fdopen(fd,'rb') as f:
  s=os.fstat(f.fileno())
  if not stat.S_ISREG(s.st_mode) or s.st_uid!=TRUSTED_UID or s.st_mode&0o022 or s.st_size>4*1024*1024:raise ValueError('Untrusted overlay input')
  return f.read()
def profile(tag):
 if not re.fullmatch(r'v\d+\.\d+\.\d+',tag):raise ValueError('Invalid stable tag')
 directory=ROOT/tag
 if not directory.exists():return None
 s=directory.lstat()
 if not stat.S_ISDIR(s.st_mode) or s.st_uid!=TRUSTED_UID or s.st_mode&0o022:raise ValueError('Untrusted overlay directory')
 raw=read_regular(directory/'manifest.json');meta=json.loads(raw)
 if meta.get('tag')!=tag or set(meta.get('files',{}))!=FILES or not re.fullmatch(r'[a-f0-9]{64}',meta.get('source_archive_sha256','')):raise ValueError('Invalid overlay manifest')
 contents={}
 for name in sorted(FILES):
  data=read_regular(directory/name)
  if sha(data)!=meta['files'][name]:raise ValueError('Overlay checksum mismatch')
  contents[name]=data
 return {'tag':tag,'identity':sha(raw),'metadata':meta,'contents':contents}
def write_staging(src,name,data,uid,gid):
 if name not in FILES|{'Containerfile.autoupdate'}:raise ValueError('Unsupported staging file')
 fd=os.open(src,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
 try:
  try:out=os.open(name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o644,dir_fd=fd)
  except FileExistsError:
   out=os.open(name,os.O_WRONLY|os.O_NOFOLLOW,dir_fd=fd)
   st=os.fstat(out)
   if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or st.st_uid!=uid:
    os.close(out);raise ValueError('Unsafe existing staging file')
  with os.fdopen(out,'wb') as f:
   os.ftruncate(f.fileno(),0);f.write(data);os.fchmod(f.fileno(),0o644);os.fchown(f.fileno(),uid,gid)
 finally:os.close(fd)
def apply(src,selected,source_sha,uid,gid):
 if selected is None:return None
 if source_sha!=selected['metadata']['source_archive_sha256']:raise ValueError('Upstream archive changed; overlay refused')
 for name,data in selected['contents'].items():write_staging(src,name,data,uid,gid)
 return {'tag':selected['tag'],'identity':selected['identity'],'source_archive_verified':True}
