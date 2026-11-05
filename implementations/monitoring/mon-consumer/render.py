"""Render reviewed Prometheus inputs into a new owned prefix; never deploys or reloads."""
import argparse,hashlib,ipaddress,json,os,pathlib,re,stat
EXPECTED={'/etc/prometheus/prometheus.yml','/etc/systemd/system/prometheus.service','/etc/systemd/system/prometheus.service.d/05-access-control.conf'}|{'/etc/prometheus/rules/'+n+'.yml' for n in ('daemon-capture-health','daemon-critical-replica','daemon-email-delivery','daemon-forge-backup','daemon-monitoring-supervision','daemon-security-onion','daemon')}
TOKEN=re.compile(r'\{\{([A-Z][A-Z0-9_]*)\}\}')
class Refuse(ValueError):pass

def values(schema,bindings):
 if not isinstance(schema,dict) or not isinstance(bindings,dict) or set(schema)!=set(bindings):raise Refuse('binding_set')
 for k,v in bindings.items():
  if not re.fullmatch('[A-Z][A-Z0-9_]*',k) or not isinstance(v,str) or (schema.get(k)!='expression_string' and not re.fullmatch(r'[A-Za-z0-9._:\-]{1,160}',v)):raise Refuse('binding_value')
  if schema[k]=='expression_string':
   if not 0<len(v)<=256 or any(c in v for c in ['\n','\r','\x00','"']):raise Refuse('expression_binding')
  elif schema[k]=='ipv4':
   try:ipaddress.IPv4Address(v)
   except ValueError:raise Refuse('ipv4_binding') from None
  elif schema[k]=='label':
   if not re.fullmatch('[A-Za-z0-9_.-]{1,160}',v):raise Refuse('label_binding')
  elif schema[k]=='endpoint':
   host,sep,port=v.partition(':')
   if not re.fullmatch('[A-Za-z0-9_.-]+',host) or sep and (not port.isdigit() or not 1<=int(port)<=65535):raise Refuse('endpoint_binding')
   if re.fullmatch('[0-9.]+',host):
    try:ipaddress.IPv4Address(host)
    except ValueError:raise Refuse('endpoint_ipv4') from None
  else:raise Refuse('binding_type')
 return bindings

def prepare(bundle,profile):
 bundle=pathlib.Path(bundle);raw=(bundle/'BUNDLE.json').read_bytes();d=json.loads(raw)
 if set(d)!={'schema_version','bindings','files'} or d['schema_version']!=1 or len(d['files'])!=10:raise Refuse('bundle_schema')
 bind=values(d['bindings'],profile);out={};used=set()
 for row in d['files']:
  if set(row)!={'path','source','sha256'}:raise Refuse('file_schema')
  target=row['path'];source=row['source'];relative=pathlib.PurePosixPath(target)
  if target in out or target not in EXPECTED or any(x in ['.','..'] for x in relative.parts) or source!='templates/'+target.removeprefix('/'):raise Refuse('target_scope')
  p=bundle/source
  for part in [p,*list(p.parents)[:len(pathlib.PurePosixPath(source).parts)-1]]:
   if part.is_symlink():raise Refuse('source_symlink')
  st=p.lstat()
  if not stat.S_ISREG(st.st_mode) or st.st_size>262144:raise Refuse('source_type_or_bound')
  b=p.read_bytes()
  if hashlib.sha256(b).hexdigest()!=row['sha256']:raise Refuse('source_digest')
  text=b.decode('utf-8','strict')
  def sub(m):
   if m[1] not in bind:raise Refuse('unknown_symbol')
   used.add(m[1]);return bind[m[1]]
  text=TOKEN.sub(sub,text)
  if '{{' in text or '}}' in text:raise Refuse('unresolved_symbol')
  out[target]=text.encode()
 if set(out)!=EXPECTED:raise Refuse('file_set')
 if used!=set(bind):raise Refuse('unused_binding')
 return out

def render(bundle,profile,output):
 out=prepare(bundle,profile);p=pathlib.Path(output)
 if not p.is_absolute() or p.exists() or p.is_symlink():raise Refuse('new_absolute_output_required')
 s=p.parent.lstat()
 if not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.geteuid() or s.st_mode&0o022:raise Refuse('unsafe_output_parent')
 p.mkdir(mode=0o700)
 for name,data in out.items():
  dst=p/name.removeprefix('/');dst.parent.mkdir(parents=True,exist_ok=True)
  fd=os.open(dst,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o644)
  with os.fdopen(fd,'wb') as f:os.fchmod(f.fileno(),0o644);f.write(data)
 return {'files':len(out),'service_actions_submitted':0,'production_placement':False}

def main():
 p=argparse.ArgumentParser();p.add_argument('--bindings',required=True);p.add_argument('--output',required=True);a=p.parse_args()
 try:
  s=os.lstat(a.bindings)
  if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.geteuid() or s.st_mode&0o077:raise Refuse('unsafe_bindings_file')
  r=render(pathlib.Path(__file__).parent,json.loads(pathlib.Path(a.bindings).read_text()),a.output);print(json.dumps(r));return 0
 except Exception as e:print(json.dumps({'state':'stopped','reason':str(e) if isinstance(e,Refuse) else 'source_or_profile_unavailable'}));return 2
if __name__=='__main__':raise SystemExit(main())
