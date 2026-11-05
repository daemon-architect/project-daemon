"""Two fixed Enterprise package sources over existing forced, pinned identities."""
import base64,gzip,io,ipaddress,json,os,pathlib,re,stat,subprocess,time
PROFILE=pathlib.Path('/etc/daemon/enterprise-package-observers.json')
NAMES=('WAZUH','QUORUM-01')
TOKEN='daemon-package-metadata-v1'
ALLOWED={'etc/os-release','etc/debian_version','etc/redhat-release','etc/system-release','var/lib/dpkg/status','usr/lib/sysimage/rpm/rpmdb.sqlite','var/lib/rpm/rpmdb.sqlite'}
MAX_RAW=256*1024*1024
MAX_ENCODED=48*1024*1024

def validate(p):
 if not isinstance(p,dict) or set(p)!={'name','address','identity_file','known_hosts'} or p['name'] not in NAMES:raise ValueError('Invalid observer profile')
 ip=ipaddress.IPv4Address(p['address'])
 if not any(ip in n for n in [ipaddress.ip_network('10.0.0.0/8'),ipaddress.ip_network('172.16.0.0/12'),ipaddress.ip_network('192.168.0.0/16')]):raise ValueError('Private management address required')
 if any(not isinstance(p[k],str) or not pathlib.Path(p[k]).is_absolute() or '..' in pathlib.Path(p[k]).parts or any(c in p[k] for c in '\n\r\0') for k in ['identity_file','known_hosts']):raise ValueError('Invalid protected file path')
 return p

def targets(path=None):
 try:
  p=pathlib.Path(path or PROFILE);st=p.lstat()
  if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.geteuid() or st.st_mode&0o077 or st.st_size>8192:raise ValueError('Unsafe profile')
  rows=json.loads(p.read_text())
  if not isinstance(rows,list) or len(rows)!=2:raise ValueError('Invalid observer count')
 except (ValueError,OSError):rows=[]
 result=[]
 for name in NAMES:
  matches=[r for r in rows if isinstance(r,dict) and r.get('name')==name]
  try:
   if len(matches)!=1:raise ValueError()
   result.append(validate(matches[0]))
  except (ValueError,TypeError,KeyError):result.append({'name':name,'profile_unavailable':True})
 return result

def command(p):
 validate(p)
 return ['ssh','-F','/dev/null','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','IdentitiesOnly=yes','-o','ConnectTimeout=5','-o','UserKnownHostsFile='+p['known_hosts'],'-i',p['identity_file'],'root@'+p['address'],TOKEN]

def validate_capture(d,now=None):
 now=time.time() if now is None else now
 if not isinstance(d,dict) or d.get('schema')!='daemon.package-metadata.v1' or d.get('available') is not True or not -5<=now-float(d.get('observed_at',0))<=120:raise ValueError('Unverified/stale metadata')
 fs=d.get('files');kernel=d.get('running_kernel')
 if not isinstance(fs,dict) or not fs or not set(fs)<=ALLOWED or not isinstance(kernel,str) or not re.fullmatch(r'[A-Za-z0-9_.+~-]{1,128}',kernel):raise ValueError('Invalid metadata')
 if not any(n in fs for n in ['var/lib/dpkg/status','usr/lib/sysimage/rpm/rpmdb.sqlite','var/lib/rpm/rpmdb.sqlite']):raise ValueError('No native package database')
 if sum(len(v) for v in fs.values() if isinstance(v,str))>MAX_ENCODED or not all(isinstance(v,str) for v in fs.values()):raise ValueError('Encoded metadata limit')
 return d

def decode(files):
 if not isinstance(files,dict) or not files or not set(files)<=ALLOWED:raise ValueError('Unexpected metadata path')
 if not all(isinstance(v,str) for v in files.values()) or sum(len(v) for v in files.values())>128*1024*1024:raise ValueError('Combined encoded metadata limit')
 out={};total=0
 for name,data in files.items():
  if not isinstance(data,str) or len(data)>96*1024*1024:raise ValueError('Invalid metadata encoding')
  compressed=base64.b64decode(data,validate=True)
  with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as f:raw=f.read(MAX_RAW-total+1)
  total+=len(raw)
  if total>MAX_RAW:raise ValueError('Expanded metadata limit')
  out[name]=raw
 return out

def collect(p):
 if p.get('profile_unavailable'):raise ValueError('Observer profile unavailable')
 for key in ['identity_file','known_hosts']:
  f=pathlib.Path(p[key]);st=f.lstat()
  if not stat.S_ISREG(st.st_mode) or st.st_uid!=0 or st.st_mode&0o022:raise ValueError('Unsafe trust input')
  if key=='identity_file' and st.st_mode&0o077:raise ValueError('Unsafe identity input')
 q=subprocess.run(command(p),capture_output=True,text=True,timeout=40)
 if q.returncode or len(q.stdout)>MAX_ENCODED:raise ValueError('Restricted metadata source unavailable')
 return validate_capture(json.loads(q.stdout))
