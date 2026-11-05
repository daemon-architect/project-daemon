#!/usr/bin/python3
"""Fixed read-only OS/package metadata response; no configuration or key files."""
import base64,gzip,json,pathlib,sqlite3,subprocess,tempfile,time
ALLOWED=('etc/os-release','etc/debian_version','etc/redhat-release','etc/system-release','var/lib/dpkg/status','usr/lib/sysimage/rpm/rpmdb.sqlite','var/lib/rpm/rpmdb.sqlite')
MAX_RAW=256*1024*1024
MAX_ENCODED=48*1024*1024

def collect():
 files={};total=0
 def add(name,raw):
  nonlocal total
  if name not in ALLOWED or len(raw)>MAX_RAW:raise ValueError('Metadata limit exceeded')
  total+=len(raw)
  if total>MAX_RAW:raise ValueError('Metadata limit exceeded')
  files[name]=base64.b64encode(gzip.compress(raw)).decode()
 for n in ALLOWED[:5]:
  p=pathlib.Path('/'+n)
  if p.is_file():
   if p.stat().st_size>MAX_RAW:raise ValueError('Metadata limit exceeded')
   add(n,p.read_bytes())
 if 'var/lib/dpkg/status' not in files:
  for n in ALLOWED[5:]:
   p=pathlib.Path('/'+n)
   if not p.is_file():continue
   with tempfile.TemporaryDirectory(prefix='daemon-package-metadata-',dir='/var/tmp') as tmp:
    source=sqlite3.connect('file:'+str(p)+'?mode=ro',uri=True,timeout=3);dest=sqlite3.connect(str(pathlib.Path(tmp)/'rpm.sqlite'),timeout=3)
    try:source.backup(dest,pages=256,sleep=.01)
    finally:dest.close();source.close()
    q=pathlib.Path(tmp)/'rpm.sqlite'
    if q.stat().st_size>MAX_RAW:raise ValueError('Metadata limit exceeded')
    add(n,q.read_bytes())
   break
 if not any(n in files for n in ALLOWED[4:]):raise ValueError('No native package database')
 out={'schema':'daemon.package-metadata.v1','available':True,'observed_at':time.time(),'files':files,'running_kernel':subprocess.check_output(['uname','-r'],text=True,timeout=3).strip()}
 if len(json.dumps(out))>MAX_ENCODED:raise ValueError('Encoded metadata limit exceeded')
 return out
if __name__=='__main__':print(json.dumps(collect()))
