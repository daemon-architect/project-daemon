#!/usr/bin/python3
"""Verify the accepted native ownership policy; repair only parent-directory UID/GID.

No content/mode changes, Salt jobs, service restarts, auth edits or network calls.
Child ownership drift fails visibly rather than blessing unknown file contents.
"""
import pathlib,json,hashlib,os,stat,tempfile,time,sys
ROOT=pathlib.Path('/var/lib/daemon/system-ownership')
RENDERERS=pathlib.Path('/usr/local/lib/daemon/salt-renderers')
def safe_root_file(p):
 s=p.lstat()
 if not stat.S_ISREG(s.st_mode) or s.st_uid!=0 or s.st_mode&0o022:raise ValueError('Untrusted policy file')
 return s
def directory_repair_required(st):
 if not stat.S_ISDIR(st.st_mode):raise ValueError('Administrative parent is not a directory')
 return st.st_uid!=0 or st.st_gid!=0
def check():
 p=ROOT/'profile.json';safe_root_file(p);profile=json.loads(p.read_text());repairs=0
 for name,digest in profile['code_sha256'].items():
  if name not in ['daemon_system_ownership.py','daemon_vendor_source.py']:raise ValueError('Unreviewed renderer')
  p=RENDERERS/name;safe_root_file(p)
  if hashlib.sha256(p.read_bytes()).hexdigest()!=digest:raise ValueError('Renderer revision changed')
 p=pathlib.Path('/etc/salt/master.d/91-daemon-system-ownership-roots.conf');safe_root_file(p)
 if json.loads(p.read_text())!={'file_roots':profile['expected_master_roots']}:raise ValueError('Native roots changed')
 for name in profile['namespaces']:
  if not isinstance(name,str) or any(not part or not all(c.isalnum() or c in '_-' for c in part) for part in name.split('.')):raise ValueError('Unreviewed namespace')
  p=(pathlib.Path(profile['overlay_root'])/pathlib.Path(*name.split('.'))).with_suffix('.sls');safe_root_file(p)
  if p.read_text()!=profile['wrapper_header']:raise ValueError('Native wrapper changed')
 p=pathlib.Path('/usr/sbin');before=p.lstat()
 if directory_repair_required(before):
  os.chown(p,0,0,follow_symlinks=False);after=p.lstat()
  if (after.st_uid,after.st_gid)!=(0,0) or stat.S_IMODE(after.st_mode)!=stat.S_IMODE(before.st_mode):raise ValueError('Directory repair acceptance failed')
  repairs+=1
 children=0;drift=0
 for p in pathlib.Path('/usr/sbin').rglob('*'):
  s=p.lstat();children+=1
  if s.st_uid!=0 or s.st_gid!=0:drift+=1
 if drift:raise ValueError('Administrative child ownership needs native reconciliation')
 return {'success':True,'checked_at':time.time(),'namespace_count':len(profile['namespaces']),'administrative_children_checked':children,'parent_metadata_repairs':repairs,'native_policy_files_verified':True,'child_ownership_verified':True,'service_restart_requested':False,'content_or_modes_changed':False}
def save(v):
 ROOT.mkdir(mode=0o700,parents=True,exist_ok=True);fd,n=tempfile.mkstemp(dir=ROOT)
 with os.fdopen(fd,'w') as f:os.fchmod(f.fileno(),0o600);json.dump(v,f);f.write('\n');f.flush();os.fsync(f.fileno())
 os.replace(n,ROOT/'last-check.json');d=os.open(ROOT,os.O_RDONLY|os.O_DIRECTORY)
 try:os.fsync(d)
 finally:os.close(d)
def main():
 try:r=check();code=0
 except Exception as e:r={'success':False,'checked_at':time.time(),'error_class':type(e).__name__,'reason':str(e) if isinstance(e,ValueError) else 'Policy check could not complete','service_restart_requested':False};code=1
 save(r);print('Argus administrative ownership: '+('verified; parent metadata repairs='+str(r['parent_metadata_repairs']) if code==0 else r['reason']));return code
if __name__=='__main__':sys.exit(main())
