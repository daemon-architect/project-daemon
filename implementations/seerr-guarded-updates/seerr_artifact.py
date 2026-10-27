"""Copy only owned regular files and internal relative symlinks into a protected artifact."""
import hashlib,os,pathlib,shutil,stat,time
MAX_FILE=2000*1024**2
MAX_TOTAL=8*1024**3
MAX_FILES=150000

def seal_export(source,private_parent,source_uid):
 private_parent=pathlib.Path(private_parent);s=private_parent.lstat()
 if not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.geteuid() or s.st_mode&0o077:raise ValueError('Protected artifact parent required')
 sealed=private_parent/('sealed-'+str(time.time_ns()));sealed.mkdir(mode=0o700);counts={'files':0,'bytes':0};links=[];tree=hashlib.sha256()
 def copy_directory(fd,destination):
  st=os.fstat(fd)
  if st.st_uid!=source_uid:raise ValueError('Unexpected source directory owner')
  for name in sorted(os.listdir(fd)):
   item=os.stat(name,dir_fd=fd,follow_symlinks=False);target=destination/name;counts['files']+=1
   if counts['files']>MAX_FILES:raise ValueError('Artifact file bound exceeded')
   if stat.S_ISLNK(item.st_mode):
    link=os.readlink(name,dir_fd=fd)
    if os.path.isabs(link):raise ValueError('Absolute artifact symlink rejected')
    target.symlink_to(link);links.append(target);tree.update(('L\0'+str(target.relative_to(sealed))+'\0'+link+'\0').encode())
   elif stat.S_ISDIR(item.st_mode):
    child=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd)
    try:target.mkdir(mode=0o700);copy_directory(child,target);target.chmod(0o755)
    finally:os.close(child)
   elif stat.S_ISREG(item.st_mode):
    handle=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd)
    with os.fdopen(handle,'rb') as src:
     before=os.fstat(src.fileno())
     if not stat.S_ISREG(before.st_mode) or before.st_uid!=source_uid or before.st_size>MAX_FILE:raise ValueError('Unsafe artifact source file')
     h=hashlib.sha256();written=0
     with target.open('xb') as dst:
      for block in iter(lambda:src.read(1024*1024),b''):
       written+=len(block);counts['bytes']+=len(block)
       if written>MAX_FILE or counts['bytes']>MAX_TOTAL:raise ValueError('Artifact size bound exceeded')
       dst.write(block);h.update(block)
     after=os.fstat(src.fileno())
     identity=lambda x:(x.st_dev,x.st_ino,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
     if identity(before)!=identity(after) or written!=before.st_size:raise ValueError('Artifact changed while copying')
     target.chmod(0o755 if before.st_mode&0o111 else 0o644);tree.update(('F\0'+str(target.relative_to(sealed))+'\0'+h.hexdigest()+'\0').encode())
   else:raise ValueError('Nonregular artifact entry rejected')
 fd=None
 try:
  fd=os.open(source,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
  copy_directory(fd,sealed)
  for link in links:
   target=link.resolve()
   if sealed not in target.parents and target!=sealed:raise ValueError('Escaping artifact symlink rejected')
  sealed.chmod(0o755)
  return sealed,{**counts,'tree_sha256':tree.hexdigest(),'mutable_by_build_user':False}
 except Exception:
  shutil.rmtree(sealed);raise
 finally:
  if fd is not None:os.close(fd)


def inspect_sealed(source):
 """Revalidate the entire protected artifact before reuse; no mutable build inputs."""
 source=pathlib.Path(source);counts={'files':0,'bytes':0};tree=hashlib.sha256();links=[]
 def walk(fd,relative):
  st=os.fstat(fd)
  if st.st_uid!=os.geteuid() or st.st_mode&0o022:raise ValueError('Artifact directory is not protected')
  for name in sorted(os.listdir(fd)):
   item=os.stat(name,dir_fd=fd,follow_symlinks=False);rel=relative/name;counts['files']+=1
   if counts['files']>MAX_FILES:raise ValueError('Artifact file bound exceeded')
   if item.st_uid!=os.geteuid():raise ValueError('Artifact owner changed')
   if stat.S_ISLNK(item.st_mode):
    link=os.readlink(name,dir_fd=fd)
    if os.path.isabs(link):raise ValueError('Absolute artifact symlink rejected')
    links.append(source/rel);tree.update(('L\0'+str(rel)+'\0'+link+'\0').encode())
   elif stat.S_ISDIR(item.st_mode):
    child=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd)
    try:walk(child,rel)
    finally:os.close(child)
   elif stat.S_ISREG(item.st_mode):
    if item.st_mode&0o6022 or item.st_nlink!=1 or item.st_size>MAX_FILE:raise ValueError('Unsafe sealed file')
    handle=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd);h=hashlib.sha256()
    with os.fdopen(handle,'rb') as f:
     before=os.fstat(f.fileno());size=0
     for block in iter(lambda:f.read(1024*1024),b''):
      size+=len(block);counts['bytes']+=len(block)
      if size>MAX_FILE or counts['bytes']>MAX_TOTAL:raise ValueError('Artifact size bound exceeded')
      h.update(block)
     after=os.fstat(f.fileno())
     identity=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
     if identity(before)!=identity(after) or size!=before.st_size:raise ValueError('Artifact changed during verification')
    tree.update(('F\0'+str(rel)+'\0'+h.hexdigest()+'\0').encode())
   else:raise ValueError('Nonregular artifact entry rejected')
 fd=os.open(source,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
 try:walk(fd,pathlib.Path('.'))
 finally:os.close(fd)
 for link in links:
  resolved=link.resolve()
  if source not in resolved.parents and resolved!=source:raise ValueError('Escaping artifact symlink rejected')
 return {**counts,'tree_sha256':tree.hexdigest(),'mutable_by_build_user':False}
