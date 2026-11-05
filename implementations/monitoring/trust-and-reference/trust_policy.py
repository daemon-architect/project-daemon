#!/usr/bin/python3
"""Shadow-generate current public trust policy; never alter system anchors/baseline."""
import os,pathlib,stat,hashlib,json,re,ssl,subprocess,tempfile,time,collections
ANCHORS=pathlib.Path('/etc/pki/ca-trust/source/anchors')
EXPORT=pathlib.Path('/etc/pki/ca-trust/extracted/pem/directory-hash')
LINKS=pathlib.Path('/etc/pki/tls/certs')
BASELINE=pathlib.Path('/var/lib/aide/aide.daemon.db.gz')
TRIAGE=pathlib.Path('/var/lib/daemon/integrity/triage-details.json')
HASH_NAME=re.compile(r'[0-9a-f]{8}\.\d{1,4}')
class Review(ValueError):pass

def read(path,limit,uid=0):
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 with os.fdopen(fd,'rb') as f:
  st=os.fstat(f.fileno())
  if not stat.S_ISREG(st.st_mode) or st.st_uid!=uid or st.st_mode&0o022 or st.st_size>limit:raise Review('unsafe_input')
  raw=f.read(limit+1);after=os.fstat(f.fileno())
 def ident(s):return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
 if len(raw)>limit or ident(st)!=ident(after) or ident(after)!=ident(path.lstat()):raise Review('input_changed')
 return raw

def fingerprints(raw):
 if b'PRIVATE KEY' in raw:raise Review('private_material_in_public_trust_path')
 matches=re.findall(rb'-----BEGIN CERTIFICATE-----\s+.*?-----END CERTIFICATE-----',raw,re.S)
 if not matches or len(matches)>512:raise Review('certificate_schema')
 rest=raw
 out=set()
 for m in matches:
  out.add(hashlib.sha256(ssl.PEM_cert_to_DER_cert(m.decode('ascii'))).hexdigest());rest=rest.replace(m,b'')
 if any(l.strip() and not l.lstrip().startswith(b'#') for l in rest.splitlines()):raise Review('unexpected_certificate_content')
 return out

def compare_sets(expected,actual):
 return {'missing':len(set(expected)-set(actual)),'unexpected':len(set(actual)-set(expected))}

def policy_extras(root,verified,anchor_root=None):
 return sum((p.is_symlink() or not p.is_dir()) and (anchor_root is None or not p.is_relative_to(anchor_root)) and str(p) not in verified for p in root.rglob('*'))

def approved_compatibility_link(path,approved_targets,verified_inputs,uid=0):
 try:
  st=path.lstat();target=path.resolve(strict=True)
  return stat.S_ISLNK(st.st_mode) and st.st_uid==uid and str(target) in approved_targets and str(target) in verified_inputs and target.is_file()
 except OSError:return False

def policy_inventory():
 out=[]
 for root in [pathlib.Path('/etc/pki/ca-trust/source'),pathlib.Path('/usr/share/pki/ca-trust-source')]:
  if not root.is_dir() or root.is_symlink() or root.stat().st_uid!=0 or root.stat().st_mode&0o022:raise Review('unsafe_policy_directory')
  paths=sorted(root.rglob('*'))
  if len(paths)>4096:raise Review('policy_inventory_limit')
  for p in paths:
   s=p.lstat()
   if stat.S_ISDIR(s.st_mode) and (s.st_uid!=0 or s.st_mode&0o022):raise Review('unsafe_policy_directory')
   out.append((str(p),s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_mode,s.st_uid,s.st_gid))
 return out

def rpm_source_check():
 import rpm
 ts=rpm.TransactionSet();count=0;mismatches=0;roles=set();verified_inputs=set()
 prefixes=('/usr/share/pki/ca-trust-legacy/','/usr/bin/ca-legacy','/etc/pki/ca-trust/source/','/usr/share/pki/ca-trust-source/','/usr/bin/trust','/usr/bin/update-ca-trust','/usr/lib64/pkcs11/p11-kit-trust.so','/usr/lib64/libp11-kit.so')
 for package in ['ca-certificates','p11-kit','p11-kit-trust']:
  headers=list(ts.dbMatch('name',package))
  if len(headers)!=1:raise Review('package_identity_unavailable')
  h=headers[0]
  if int(h[rpm.RPMTAG_FILEDIGESTALGO])!=8:raise Review('unsupported_package_digest')
  for name,mode,digest,flags in zip(h[rpm.RPMTAG_FILENAMES],h[rpm.RPMTAG_FILEMODES],h[rpm.RPMTAG_FILEDIGESTS],h[rpm.RPMTAG_FILEFLAGS]):
   if not any(name.startswith(x) for x in prefixes) or not stat.S_ISREG(mode) or flags&rpm.RPMFILE_GHOST:continue
   if not re.fullmatch('[0-9a-f]{64}',digest or ''):raise Review('package_reference_missing')
   count+=1
   try:match=hashlib.sha256(read(pathlib.Path(name),32*1024**2)).hexdigest()==digest
   except (OSError,Review):match=False
   mismatches+=not match
   if match:verified_inputs.add(name)
   if name=='/usr/bin/trust':roles.add('extractor')
   if name.endswith('/ca-bundle.trust.p11-kit'):roles.add('vendor_policy')
   if 'pkcs11/p11-kit-trust.so' in name:roles.add('module')
 if roles!={'extractor','vendor_policy','module'}:raise Review('package_prerequisite_missing')
 return {'checked':count,'mismatches':mismatches,'reference':'installed RPM metadata; not a new repository-signature verification'},verified_inputs

def directory(path):
 if not path.is_dir() or path.is_symlink():raise Review('export_directory_unavailable')
 rows={};files=list(path.iterdir())
 if len(files)>4096:raise Review('export_inventory_limit')
 for p in files:
  if p.name.endswith('.pem'):
   rows[p.name]=('certificate',tuple(sorted(fingerprints(read(p,2*1024**2)))))
  elif HASH_NAME.fullmatch(p.name):
   if not p.is_symlink():raise Review('hash_entry_not_link')
   target=p.resolve(strict=True)
   if target.parent!=path.resolve() or not target.name.endswith('.pem'):raise Review('hash_link_escape')
   rows[p.name]=('link',target.name)
  else:raise Review('unexpected_export_entry')
 return rows

def audit(expected_anchors,rows=None,report_date=None):
 if not isinstance(expected_anchors,list) or not expected_anchors or len(expected_anchors)>32 or len(set(expected_anchors))!=len(expected_anchors) or any(not re.fullmatch('[0-9a-f]{64}',x) for x in expected_anchors):raise Review('explicit_public_anchor_pins_required')
 baseline=hashlib.sha256(read(BASELINE,128*1024**2)).hexdigest();before=policy_inventory();out={'schema':'daemon.trust-policy.v1','available':False,'observed_at':time.time(),'state':'review_required','baseline_accepted':False,'system_trust_changed':False}
 out['vendor_sources'],verified_inputs=rpm_source_check();local=set();files=list(ANCHORS.rglob('*'))
 if len(files)>64:raise Review('anchor_inventory_limit')
 for p in files:
  if p.is_dir() and not p.is_symlink():continue
  local.update(fingerprints(read(p,2*1024**2)))
 legacy_link=pathlib.Path('/etc/pki/ca-trust/source/ca-bundle.legacy.crt')
 approved_legacy={'/usr/share/pki/ca-trust-legacy/ca-bundle.legacy.default.crt','/usr/share/pki/ca-trust-legacy/ca-bundle.legacy.disable.crt'}
 out['legacy_policy_link_verified']=approved_compatibility_link(legacy_link,approved_legacy,verified_inputs)
 if out['legacy_policy_link_verified']:verified_inputs.add(str(legacy_link))
 local_root=pathlib.Path('/etc/pki/ca-trust/source');vendor_root=pathlib.Path('/usr/share/pki/ca-trust-source')
 out['unapproved_local_policy_inputs']=policy_extras(local_root,verified_inputs,ANCHORS)
 out['unapproved_vendor_policy_inputs']=policy_extras(vendor_root,verified_inputs)
 out['local_anchor_count']=len(local);out['unrecognized_local_anchor_count']=len(local-set(expected_anchors))
 with tempfile.TemporaryDirectory(prefix='daemon-trust-shadow-') as tmp:
  dest=pathlib.Path(tmp)/'expected';q=subprocess.run(['trust','extract','--format=pem-directory-hash','--filter=ca-anchors','--purpose=server-auth',str(dest)],capture_output=True,timeout=45)
  if q.returncode:raise Review('native_extraction_failed')
  expected=directory(dest);actual=directory(EXPORT);diff=compare_sets(expected,actual);diff['different']=sum(expected[k]!=actual[k] for k in set(expected)&set(actual));out['derived_export']=diff;out['derived_certificates']=sum(x[0]=='certificate' for x in expected.values())
  expected_links={n:v for n,v in expected.items() if v[0]=='link'};observed_links={p.name:p.resolve(strict=True) for p in LINKS.iterdir() if HASH_NAME.fullmatch(p.name)};out['compatibility_links']=compare_sets(expected_links,observed_links);out['compatibility_links']['different']=sum(observed_links[n]!=EXPORT/expected[n][1] for n in set(expected_links)&set(observed_links))
  triage=json.loads(read(TRIAGE,16*1024**2)) if rows is None else {'summary':{'report_date':report_date},'entries':rows};missing=[p for r in triage['entries'] if r.get('classification')=='unowned_or_multiple_owners' for p in [pathlib.Path(r['path'])] if p.parent in [EXPORT,LINKS] and not os.path.lexists(p)];out['source_report']=triage['summary']['report_date'];out['missing_historical_trust_paths']=len(missing);out['missing_paths_still_required']=sum(p.name in (expected if p.parent==EXPORT else expected_links) for p in missing);out['missing_paths_outside_current_policy']=out['missing_historical_trust_paths']-out['missing_paths_still_required']
 if before!=policy_inventory() or baseline!=hashlib.sha256(read(BASELINE,128*1024**2)).hexdigest():raise Review('policy_or_baseline_changed_during_audit')
 out['baseline_unchanged']=True;out['available']=True
 clean=out['legacy_policy_link_verified'] and out['vendor_sources']['mismatches']==0 and out['unrecognized_local_anchor_count']==0 and out['unapproved_local_policy_inputs']==0 and out['unapproved_vendor_policy_inputs']==0 and not any(out['derived_export'].values()) and not any(out['compatibility_links'].values()) and out['missing_paths_still_required']==0
 out['state']='current_policy_verified' if clean else 'review_required';out['interpretation']='Current generated trust compared with native extraction, installed vendor references and independently pinned Enterprise public anchors. Historical removal authorization and other AIDE differences remain separate; no malware-absence or baseline-acceptance claim.'
 return out

def configured(rows=None,report_date=None):
 try:
  cfg=json.loads(read(pathlib.Path('/etc/daemon/trust-policy-pins.json'),8192))
  if set(cfg)!={'schema','expected_public_anchor_sha256'} or cfg['schema']!='daemon.public-trust-pins.v1':raise Review('invalid_pin_profile')
  return audit(cfg['expected_public_anchor_sha256'],rows,report_date)
 except Exception as e:return {'schema':'daemon.trust-policy.v1','available':False,'observed_at':time.time(),'state':'unavailable','error':str(e) if isinstance(e,Review) else type(e).__name__,'baseline_accepted':False,'system_trust_changed':False}

def main():
 try:out=audit(json.load(__import__('sys').stdin)['expected_public_anchor_sha256'])
 except Exception as e:out={'schema':'daemon.trust-policy.v1','available':False,'observed_at':time.time(),'state':'unavailable','error':str(e) if isinstance(e,Review) else type(e).__name__,'baseline_accepted':False,'system_trust_changed':False}
 print(json.dumps(out));return 0 if out['available'] and out['state']=='current_policy_verified' else 1
if __name__=='__main__':raise SystemExit(main())
