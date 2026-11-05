"""Reconstruct exact adapter bytes from sanitized template plus protected local literals."""
import argparse,hashlib,json,os,pathlib,re,stat
EXPECTED={'/etc/systemd/system/daemon-alertmanager-syslog.service':420,'/usr/local/sbin/daemon-alertmanager-syslog':493}
MARK=re.compile(r'\{\{(LITERAL_[0-9]{3})\}\}')
class Refuse(ValueError):pass

def prepare(bundle,profile):
 bundle=pathlib.Path(bundle);m=json.loads((bundle/'BUNDLE.json').read_text())
 if set(m)!={'schema_version','literal_types','files'} or m['schema_version']!=1 or len(m['files'])!=2 or not isinstance(profile,dict) or set(profile)!={'literals'} or not isinstance(profile['literals'],dict) or set(profile['literals'])!=set(m['literal_types']):raise Refuse('schema_or_literal_set')
 literals=profile['literals']
 if len(literals)>256 or any(not re.fullmatch('LITERAL_[0-9]{3}',k) or not isinstance(v,str) or len(v)>16384 for k,v in literals.items()) or sum(len(v) for v in literals.values())>65536:raise Refuse('literal_bound')
 if any(v not in ['STRING','NUMBER','COMMENT','FSTRING_MIDDLE','UNIT_VALUE'] for v in m['literal_types'].values()):raise Refuse('literal_type')
 out={};used=set()
 for row in m['files']:
  if set(row)!={'path','source','sha256','rendered_sha256','mode'} or row['path'] not in EXPECTED or row['path'] in out or row['mode']!=EXPECTED[row['path']] or row['source'] not in ['unit.service.in','worker.py.in']:raise Refuse('file_scope')
  p=bundle/row['source'];s=p.lstat()
  if not stat.S_ISREG(s.st_mode) or s.st_size>65536:raise Refuse('template_type_or_bound')
  raw=p.read_bytes()
  if hashlib.sha256(raw).hexdigest()!=row['sha256']:raise Refuse('template_digest')
  text=raw.decode()
  def sub(m):
   if m[1] not in literals or m[1] in used:raise Refuse('literal_reference')
   used.add(m[1]);return literals[m[1]]
  rendered=MARK.sub(sub,text).encode()
  if hashlib.sha256(rendered).hexdigest()!=row['rendered_sha256']:raise Refuse('rendered_digest')
  out[row['path']]=(rendered,row['mode'])
 if set(out)!=set(EXPECTED) or used!=set(literals):raise Refuse('source_or_literal_coverage')
 return out

def render(bundle,profile,output):
 files=prepare(bundle,profile);p=pathlib.Path(output)
 if not p.is_absolute() or p.exists() or p.is_symlink():raise Refuse('new_output_required')
 s=p.parent.lstat()
 if not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.geteuid() or s.st_mode&0o022:raise Refuse('unsafe_parent')
 p.mkdir(mode=0o700)
 for name,(data,mode) in files.items():
  f=p/name.removeprefix('/');f.parent.mkdir(parents=True,exist_ok=True);fd=os.open(f,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode)
  with os.fdopen(fd,'wb') as dst:dst.write(data);os.fchmod(dst.fileno(),mode)
 return {'files':len(files),'exact_rendered_hashes':True,'service_actions_submitted':0,'profile_values_printed':False}

def main():
 p=argparse.ArgumentParser();p.add_argument('--profile',required=True);p.add_argument('--output',required=True);a=p.parse_args()
 try:
  s=os.lstat(a.profile)
  if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.geteuid() or s.st_mode&0o077 or s.st_size>131072:raise Refuse('unsafe_profile')
  r=render(pathlib.Path(__file__).parent,json.loads(pathlib.Path(a.profile).read_text()),a.output);print(json.dumps(r));return 0
 except Exception as e:print(json.dumps({'state':'stopped','reason':str(e) if isinstance(e,Refuse) else 'source_unavailable'}));return 2
if __name__=='__main__':raise SystemExit(main())
