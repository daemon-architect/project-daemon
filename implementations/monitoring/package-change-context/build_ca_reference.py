"""Derive public retirement evidence from two exact signed/scanned Rocky RPMs.

Never installs an RPM, executes its scripts or changes the host trust store.
"""
import argparse,base64,hashlib,json,math,os,pathlib,re,resource,ssl,stat,subprocess,tempfile,time,urllib.parse
PACKAGES={
 '2025.2.80_v9.0.305-102.el10':'fb3e6f93a2cc5b162f30e4641d937d58fa762ed482795da8ae21972b1f6a2193',
 '2026.2.92_v9.0.319-100.3.el10_2':'92645747b01d378de8db932103b444c80e16afb39852b628e345a4d9515b4ce6'}
SOURCE='./usr/share/pki/ca-trust-source/ca-bundle.trust.p11-kit'
class EvidenceError(ValueError):pass

def public_source(data):
 if len(data)>32*1024**2:raise EvidenceError('payload_limit')
 offset=0;seen=set();found=None
 for _ in range(5000):
  if offset+110>len(data) or data[offset:offset+6] not in [b'070701',b'070702']:raise EvidenceError('payload_header_invalid')
  try:f=[int(data[offset+6+j*8:offset+14+j*8],16) for j in range(13)]
  except ValueError:raise EvidenceError('payload_header_invalid') from None
  mode,size,n=f[1],f[6],f[11];offset+=110
  if not 1<n<=4096 or offset+n>len(data) or data[offset+n-1]!=0:raise EvidenceError('payload_name_invalid')
  name=data[offset:offset+n-1].decode('utf-8','strict');offset=(offset+n+3)//4*4
  if name=='TRAILER!!!':
   if found is None:raise EvidenceError('public_source_missing')
   return found
  parts=name.removeprefix('./').split('/')
  if name.startswith('/') or any(p in ['', '.', '..'] for p in parts) or '\\' in name or name in seen:raise EvidenceError('payload_path_invalid')
  seen.add(name)
  if size>16*1024**2 or offset+size>len(data):raise EvidenceError('payload_size_invalid')
  if name==SOURCE:
   if not stat.S_ISREG(mode) or found is not None:raise EvidenceError('public_source_type_invalid')
   found=data[offset:offset+size]
  offset=(offset+size+3)//4*4
 raise EvidenceError('payload_entry_limit')

def certificates(raw):
 if len(raw)>8*1024**2 or b'PRIVATE KEY' in raw:raise EvidenceError('public_source_rejected')
 records={}
 for block in re.findall(b'-----BEGIN CERTIFICATE-----\r?\n.*?-----END CERTIFICATE-----',raw,re.S):
  pem=block.replace(b'\r\n',b'\n')+b'\n'
  try:der=ssl.PEM_cert_to_DER_cert(pem.decode('ascii'))
  except (ValueError,UnicodeError):raise EvidenceError('certificate_encoding_invalid') from None
  if ssl.DER_cert_to_PEM_cert(der).encode('ascii')!=pem:raise EvidenceError('certificate_not_canonical')
  digest=hashlib.sha512(pem).hexdigest()
  if digest in records:raise EvidenceError('duplicate_public_certificate')
  records[digest]={'certificate_sha256':hashlib.sha256(der).hexdigest(),'pem_sha512':digest,'pem':pem}
 if not 100<=len(records)<=1000:raise EvidenceError('public_certificate_count_invalid')
 return records

def reference(path,version):
 st=path.lstat()
 if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.geteuid() or st.st_mode&0o022 or st.st_nlink!=1 or not 0<st.st_size<2*1024**2:raise EvidenceError('unsafe_package')
 digest=hashlib.sha256(path.read_bytes()).hexdigest()
 if digest!=PACKAGES[version]:raise EvidenceError('exact_package_digest_mismatch')
 receipt=path.with_suffix('.scan.json');rs=receipt.lstat()
 if not stat.S_ISREG(rs.st_mode) or rs.st_uid!=os.geteuid() or rs.st_mode&0o022 or not 0<rs.st_size<=16384:raise EvidenceError('unsafe_scan_receipt')
 scan=json.loads(receipt.read_text());stamp=scan.get('observed_at');age=scan.get('definition_age_seconds')
 if type(stamp) not in [int,float] or type(age) not in [int,float] or not math.isfinite(stamp) or not math.isfinite(age) or not 0<=time.time()-stamp<=48*3600 or not 0<=age<=48*3600:raise EvidenceError('reference_scan_stale_or_future')
 if scan.get('sha256')!=digest or scan.get('complete_clean_result') is not True or scan.get('state')!='passed' or scan.get('limit_alerts_enabled') is not True or scan.get('encrypted_archive_alerts_enabled') is not True:raise EvidenceError('complete_reference_scan_missing')
 q=subprocess.run(['rpmkeys','--checksig',str(path)],capture_output=True,text=True,timeout=15)
 if q.returncode or 'signatures OK' not in q.stdout:raise EvidenceError('distribution_signature_rejected')
 q=subprocess.run(['rpm','-qp','--qf','%{NAME} %{VERSION}-%{RELEASE} %{ARCH}',str(path)],capture_output=True,text=True,timeout=15)
 if q.returncode or q.stdout.strip()!='ca-certificates '+version+' noarch':raise EvidenceError('package_identity_rejected')
 q=subprocess.run(['rpm','-qlp',str(path)],capture_output=True,text=True,timeout=15)
 if q.returncode:raise EvidenceError('package_inventory_failed')
 paths=set(q.stdout.splitlines())
 with tempfile.TemporaryDirectory(prefix='daemon-ca-reference-') as d:
  out=pathlib.Path(d)/'payload.cpio'
  def limit():resource.setrlimit(resource.RLIMIT_FSIZE,(32*1024**2,32*1024**2))
  with out.open('xb') as f:q=subprocess.run(['rpm2cpio',str(path)],stdout=f,stderr=subprocess.DEVNULL,timeout=20,preexec_fn=limit)
  if q.returncode:raise EvidenceError('bounded_payload_read_failed')
  raw=public_source(out.read_bytes())
 if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:raise EvidenceError('package_changed')
 return paths,certificates(raw),hashlib.sha256(raw).hexdigest()

def build(root):
 old,new=PACKAGES;oldpaths,oldcerts,oldsource=reference(root/('ca-certificates-'+old+'.noarch.rpm'),old);newpaths,newcerts,newsource=reference(root/('ca-certificates-'+new+'.noarch.rpm'),new)
 retired=[]
 for digest in sorted(oldcerts):
  row=oldcerts[digest];q=subprocess.run(['openssl','x509','-noout','-subject_hash','-subject_hash_old'],input=row['pem'],capture_output=True,timeout=5);hashes=q.stdout.decode('ascii').splitlines()
  if q.returncode or len(hashes)!=2 or any(not re.fullmatch('[0-9a-f]{8}',v) for v in hashes):raise EvidenceError('public_certificate_parse_failed')
  retired.append({k:v for k,v in row.items() if k!='pem'}|{'subject_hashes':hashes,'present_in_new_public_source':digest in newcerts})
 retired_paths=sorted(x for x in oldpaths-newpaths if x.startswith('/etc/pki/'))
 alias_hashes={pathlib.Path(p).name.split('.')[0] for p in retired_paths if re.fullmatch(r'[0-9a-f]{8}\.[0-9]+',pathlib.Path(p).name)}
 retired=[r for r in retired if any(h in alias_hashes for h in r['subject_hashes'])]
 return {'schema_version':1,'old_version':old,'new_version':new,'package_sha256':PACKAGES,'public_source_sha256':{old:oldsource,new:newsource},'retired_paths':retired_paths,'historical_public_certificates':retired,'distribution_signatures_verified':True,'complete_artifact_scans_passed':True,'system_trust_changed':False,'limit':'Signed package path retirement and original PEM byte matching. Historical symlink targets and authorization are not established.'}

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('reference_directory',type=pathlib.Path);args=p.parse_args();print(json.dumps(build(args.reference_directory),sort_keys=True,indent=2))
