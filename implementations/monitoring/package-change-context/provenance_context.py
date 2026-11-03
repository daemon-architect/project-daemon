"""Read-only context for retained AIDE findings. No baseline/trust acceptance.

Runs inside the existing native triage job; no downloads or installation.
Only bounded aggregate results cross the management collector boundary.
"""
import base64,datetime,gzip,hashlib,json,math,os,pathlib,re,runpy,sqlite3,stat,subprocess,time,urllib.parse,xml.etree.ElementTree as ET
REFERENCE=pathlib.Path('/usr/local/share/daemon/ca-retirement-reference.json')
REFERENCE_SHA256='14dd14b4897040ccd3e5f4c42abe0144a060daea8fbf1912231ae3bd6fdbadb5'
WORKER=pathlib.Path('/usr/local/sbin/daemon-media-provenance')
WORKER_SHA256='a2b4920fc2376b2fee3f2c829c351e706ed4bf8a00ff0147cb4dd4058465fd82'
BASELINE=pathlib.Path('/var/lib/aide/aide.daemon.db.gz')
APP_ROOT=pathlib.Path('/var/lib/daemon/app-provenance')
class EvidenceError(ValueError):pass

def identity(s):return s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns

def protected(path,limit,owners=(0,)):
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 with os.fdopen(fd,'rb') as f:
  s=os.fstat(f.fileno())
  if not stat.S_ISREG(s.st_mode) or s.st_uid not in owners or s.st_mode&0o022 or not 0<s.st_size<=limit:raise EvidenceError('unsafe_evidence')
  raw=f.read(limit+1);after=os.fstat(f.fileno())
 if len(raw)>limit or identity(s)!=identity(after) or identity(after)!=identity(path.lstat()):raise EvidenceError('evidence_changed')
 return raw

def stamp_valid(stamp,now,age):return type(stamp) in [int,float] and math.isfinite(stamp) and 0<=now-stamp<=age

def baseline_digests(path,selected):
 found={};spec=None;total=0
 with gzip.open(path,'rt',encoding='utf-8',errors='strict') as source:
  for _ in range(1000000):
   line=source.readline(65537)
   if not line:break
   total+=len(line)
   if len(line)>65536 or total>256*1024**2:raise EvidenceError('baseline_limit')
   if line.startswith('@@db_spec '):
    spec=line.split()[1:]
    if spec[0]!='name' or spec.count('sha512')!=1:raise EvidenceError('baseline_schema')
    continue
   if not spec or line.startswith(('#','@@')) or not line.strip():continue
   name=urllib.parse.unquote(line.split(None,1)[0])
   if name not in selected:continue
   fields=line.split()
   if len(fields)!=len(spec) or name in found:raise EvidenceError('baseline_record')
   digest=base64.b64decode(fields[spec.index('sha512')],validate=True)
   if len(digest)!=64:raise EvidenceError('baseline_digest')
   found[name]=digest.hex()
  else:raise EvidenceError('baseline_limit')
 if spec is None:raise EvidenceError('baseline_schema')
 return found

def ca_partition(missing,baseline,reference):
 retired=set(reference['retired_paths']);catalog={r['pem_sha512']:r for r in reference['historical_public_certificates']};pem=[p for p in missing if p.endswith('.pem')];aliases=[p for p in missing if re.fullmatch(r'[0-9a-f]{8}\.[0-9]+',pathlib.Path(p).name)]
 if len(retired)!=175 or len(missing)!=len(set(missing)) or set(missing)!=retired or len(pem)!=35 or len(aliases)!=140 or set(baseline)!=set(pem):raise EvidenceError('retirement_scope_changed')
 if len(set(baseline.values()))!=35 or any(baseline[p] not in catalog for p in pem):raise EvidenceError('historical_pem_mismatch')
 hashes={h for p in pem for h in catalog[baseline[p]]['subject_hashes']}
 if any(pathlib.Path(p).name.split('.')[0] not in hashes for p in aliases):raise EvidenceError('historical_alias_unexplained')
 return {'state':'signed_package_retirement','retired_paths':175,'historical_pem_matches':35,'associated_hash_aliases':140,'baseline_accepted':False}

def completed_transition(rows,old,new):
 if not rows:return False
 latest=max(r[0] for r in rows);items=[r for r in rows if r[0]==latest]
 return len(items)==2 and {(r[1]+'-'+r[2],r[3],r[4],r[5],r[6]) for r in items}=={(old,'noarch',7,1,1),(new,'noarch',6,1,1)} and all(type(r[7]) is int and r[7]>0 for r in items)

def ca_context(rows):
 reference_raw=protected(REFERENCE,1024**2)
 if hashlib.sha256(reference_raw).hexdigest()!=REFERENCE_SHA256:raise EvidenceError('reference_changed')
 ref=json.loads(reference_raw)
 q=subprocess.run(['rpm','-q','--qf','%{VERSION}-%{RELEASE} %{ARCH}','ca-certificates'],capture_output=True,text=True,timeout=10)
 if q.returncode or q.stdout.strip()!=ref['new_version']+' noarch':raise EvidenceError('current_ca_version_changed')
 q=subprocess.run(['rpm','-V','ca-certificates','p11-kit-trust'],capture_output=True,text=True,timeout=30)
 if q.returncode or q.stdout.strip() or q.stderr.strip():raise EvidenceError('current_trust_package_difference')
 db=sqlite3.connect('file:/var/lib/dnf/history.sqlite?mode=ro',uri=True,timeout=5)
 try:history=list(db.execute("select ti.trans_id,r.version,r.release,r.arch,ti.action,ti.state,t.state,t.dt_end from rpm r join trans_item ti on ti.item_id=r.item_id join trans t on t.id=ti.trans_id where r.name='ca-certificates' order by t.id desc limit 20"))
 finally:db.close()
 if not completed_transition(history,ref['old_version'],ref['new_version']):raise EvidenceError('completed_ca_transition_missing')
 missing=[r['path'] for r in rows if r.get('classification')=='unowned_or_multiple_owners' and r.get('aide_change')=='removed' and r.get('path','').startswith('/etc/pki/') and not os.path.lexists(r['path'])]
 pem={p for p in missing if p.endswith('.pem')};before=hashlib.sha256(protected(BASELINE,64*1024**2)).hexdigest();out=ca_partition(missing,baseline_digests(BASELINE,pem),ref)
 if hashlib.sha256(protected(BASELINE,64*1024**2)).hexdigest()!=before:raise EvidenceError('baseline_changed')
 out.update(observed_at=time.time(),current_trust_packages_verified=True,completed_upgrade_verified=True,original_baseline_unchanged=True);return out

def log_sequence(text,version):
 events=[]
 for line in text.splitlines():
  parts=line.split('|',3)
  if len(parts)!=4:continue
  source,message=parts[2].strip(),parts[3].strip()
  if source=='UpdateApp' and message=='Starting Prowlarr Update Client':events.append(('start',None))
  elif source=='InstallUpdateService':
   m=re.fullmatch(r'Updating Prowlarr from version (\d+(?:\.\d+){3}) to version (\d+(?:\.\d+){3})',message)
   if m:events.append(('transition',m[2]))
   elif message=='Copying new files to target folder':events.append(('copy',None))
  elif source=='UpdateApp' and message=='Update completed successfully':events.append(('success',None))
 return events==[('start',None),('transition',version),('copy',None),('success',None)]

def layout_partition(rows):
 if not isinstance(rows,list) or len(rows)!=754:raise EvidenceError('release_inventory_changed')
 counts={k:0 for k in ['runtime_matches','updater_missing']};seen=set()
 for r in rows:
  name=r['relative_path'];state=r['state']
  if not isinstance(name,str) or name.startswith('/') or '\\' in name or '\x00' in name or any(p in ['','.','..'] for p in name.split('/')) or name in seen:raise EvidenceError('release_path_invalid')
  seen.add(name)
  if name.startswith('Prowlarr.Update/') and state=='missing':counts['updater_missing']+=1
  elif not name.startswith('Prowlarr.Update/') and state=='matches':counts['runtime_matches']+=1
  else:raise EvidenceError('runtime_or_layout_difference')
 if counts!={'runtime_matches':512,'updater_missing':242}:raise EvidenceError('release_partition_changed')
 return counts

def layout_context():
 if not WORKER.exists():return {'state':'not_applicable','baseline_accepted':False}
 if hashlib.sha256(protected(WORKER,1024**2)).hexdigest()!=WORKER_SHA256:raise EvidenceError('publisher_worker_changed')
 ns=runpy.run_path(str(WORKER),run_name='read_only_native_layout');version,uid,gid,root=ns['runtime']('Prowlarr')
 if version!='2.7.0.5723':raise EvidenceError('unreviewed_release')
 data=json.loads(protected(APP_ROOT/'Prowlarr-details.json',32*1024**2));summary=data['summary'];digest=summary.get('publisher_sha256','');now=time.time()
 if summary.get('app')!='Prowlarr' or summary.get('version_components')!=[2,7,0,5723] or summary.get('reference_antivirus_passed') is not True or summary.get('baseline_changed') is not False or not stamp_valid(summary.get('observed_at'),now,48*3600) or not re.fullmatch('[0-9a-f]{64}',digest):raise EvidenceError('publisher_reference_unavailable')
 artifact=APP_ROOT/'cache'/(digest+'.tar.gz')
 if ns['file_digest'](artifact)!=digest:raise EvidenceError('reference_digest_changed')
 manifest=ns['archive_manifest'](artifact,'Prowlarr');counts,rows=ns['compare'](root,manifest);partition=layout_partition(rows)
 unit=ns['properties']('prowlarr.service');match=re.search(r'-data=([^ ;]+)',unit.get('ExecStart',''))
 if not match or not match[1].startswith('/var/lib/'):raise EvidenceError('data_root_unavailable')
 dataroot=pathlib.Path(match[1]);config=ET.fromstring(protected(dataroot/'config.xml',1024**2,(0,uid)))
 if config.findtext('UpdateMechanism')!='BuiltIn':raise EvidenceError('unreviewed_update_mechanism')
 logs=sorted((dataroot/'UpdateLogs').glob('*'),key=lambda p:p.lstat().st_mtime)[-5:];matches=[]
 for log in logs:
  raw=protected(log,2*1024**2,(0,uid))
  if log_sequence(raw.decode('utf-8','strict'),version):matches.append(log.lstat().st_mtime)
 if len(matches)!=1 or not 0<matches[0]<=now:raise EvidenceError('ordered_update_success_not_established')
 if ns['runtime']('Prowlarr')[0]!=version or ns['file_digest'](artifact)!=digest:raise EvidenceError('application_or_reference_changed')
 return {'state':'native_update_layout_consistent','observed_at':time.time(),'reference_observed_at':summary['observed_at'],'update_log_modified_at':matches[0],'runtime_matches':partition['runtime_matches'],'updater_missing':partition['updater_missing'],'baseline_accepted':False}

def collect(rows):
 out={'schema_version':1,'observed_at':time.time(),'baseline_accepted':False}
 for key,fn in [('certificate_retirement',lambda:ca_context(rows)),('publisher_layout',layout_context)]:
  try:out[key]=fn()
  except Exception as e:out[key]={'state':'review_required','reason':str(e) if isinstance(e,EvidenceError) else 'evidence_unavailable','baseline_accepted':False}
 return out
