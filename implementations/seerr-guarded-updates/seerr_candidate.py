"""Persist non-secret sealed-candidate provenance separately from transient run status."""
import json,math,os,pathlib,re,stat
from seerr_transaction import atomic
FIELDS=('latest','reviewed_profile','artifact','candidate_path','source_sha256','node_base_digest','build_started_at')
def validate(name,value):
 if not re.fullmatch(r'v\d+\.\d+\.\d+(?:-daemon-[a-f0-9]{12})?',name):raise ValueError('Invalid candidate identity')
 if set(value)!=set(FIELDS):raise ValueError('Unexpected candidate receipt schema')
 tag=value['latest'];profile=value['reviewed_profile']
 if not isinstance(tag,str) or not re.fullmatch(r'v\d+\.\d+\.\d+',tag):raise ValueError('Invalid candidate tag')
 if profile is not None and (not isinstance(profile,str) or not re.fullmatch('[a-f0-9]{64}',profile)):raise ValueError('Invalid reviewed profile')
 expected=tag+('-daemon-'+profile[:12] if profile else '')
 if name!=expected or value['candidate_path']!='/opt/daemon-seerr/'+name:raise ValueError('Candidate path differs from receipt identity')
 if not re.fullmatch('[a-f0-9]{64}',value['source_sha256']) or not re.fullmatch('sha256:[a-f0-9]{64}',value['node_base_digest']):raise ValueError('Invalid candidate source identity')
 a=value['artifact']
 if not isinstance(a,dict) or set(a)!={'files','bytes','tree_sha256','mutable_by_build_user'} or a['mutable_by_build_user'] is not False:raise ValueError('Invalid sealed-artifact receipt')
 if not isinstance(a['files'],int) or not 0<a['files']<=150000 or not isinstance(a['bytes'],int) or not 0<a['bytes']<=8*1024**3 or not re.fullmatch('[a-f0-9]{64}',a['tree_sha256']):raise ValueError('Invalid artifact bounds')
 if not isinstance(value['build_started_at'],(int,float)) or not math.isfinite(value['build_started_at']) or value['build_started_at']<=0:raise ValueError('Invalid build timestamp')
 return value

def directory(state):
 parent=pathlib.Path(state);st=parent.lstat()
 if not stat.S_ISDIR(st.st_mode) or st.st_uid!=os.geteuid() or st.st_mode&0o077:raise ValueError('Protected state required')
 p=parent/'candidates';p.mkdir(mode=0o700,exist_ok=True);st=p.lstat()
 if not stat.S_ISDIR(st.st_mode) or st.st_uid!=os.geteuid() or st.st_mode&0o077:raise ValueError('Protected candidate receipts required')
 return p

def store(state,name,result):
 value={k:result[k] for k in FIELDS};validate(name,value);p=directory(state)/(name+'.json');atomic(p,json.dumps(value).encode());return value

def load(state,name):
 if not re.fullmatch(r'v\d+\.\d+\.\d+(?:-daemon-[a-f0-9]{12})?',name):raise ValueError('Invalid candidate identity')
 p=directory(state)/(name+'.json')
 try:fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 except FileNotFoundError:return None
 with os.fdopen(fd,'rb') as f:
  st=os.fstat(f.fileno())
  if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.geteuid() or st.st_mode&0o077 or st.st_nlink!=1 or st.st_size>65536:raise ValueError('Unsafe candidate receipt')
  return validate(name,json.load(f))
