"""Read-only distrust attribution using an isolated public-certificate export; no trust changes."""
import base64,collections,gzip,hashlib,json,os,pathlib,re,resource,ssl,stat,subprocess,tempfile,time,urllib.parse
MAX_CATALOG=8*1024**2
class EvidenceError(ValueError):pass

def export_catalog(work,runner=subprocess.run):
 st=work.lstat()
 if not stat.S_ISDIR(st.st_mode) or st.st_uid!=os.geteuid() or st.st_mode&0o077:raise EvidenceError('unsafe_scratch_directory')
 dest=work/'distrusted.pem'
 if os.path.lexists(dest):raise EvidenceError('scratch_destination_exists')
 def limit():resource.setrlimit(resource.RLIMIT_FSIZE,(MAX_CATALOG,MAX_CATALOG))
 q=runner(['trust','extract','--filter=blocklist','--format=pem-bundle',str(dest)],capture_output=True,timeout=30,preexec_fn=limit)
 if q.returncode:raise EvidenceError('native_distrust_export_failed')
 st=dest.lstat()
 if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.geteuid() or st.st_mode&0o022 or st.st_size>MAX_CATALOG:raise EvidenceError('unsafe_catalog_result')
 raw=dest.read_bytes()
 if b'PRIVATE KEY' in raw:raise EvidenceError('unexpected_catalog_material')
 return raw

def baseline_digests(path,selected):
 if len(selected)>20000:raise EvidenceError('baseline_selection_excess')
 found={};spec=None;total=0
 with gzip.open(path,'rt',encoding='utf-8',errors='strict') as source:
  for count in range(1000000):
   line=source.readline(65537)
   if not line:break
   total+=len(line)
   if len(line)>65536 or total>256*1024**2:raise EvidenceError('baseline_input_excess')
   if line.startswith('@@db_spec '):
    spec=line.split()[1:]
    if spec[0]!='name' or spec.count('sha512')!=1:raise EvidenceError('baseline_schema_unavailable')
    continue
   if not spec or line.startswith(('#','@@')):continue
   first=line.split(None,1)[0] if line.strip() else '';name=urllib.parse.unquote(first)
   if name not in selected:continue
   fields=line.split()
   if len(fields)!=len(spec) or name in found:raise EvidenceError('baseline_selected_record_invalid')
   try:digest=base64.b64decode(fields[spec.index('sha512')],validate=True)
   except ValueError:raise EvidenceError('baseline_digest_invalid') from None
   if len(digest)!=64:raise EvidenceError('baseline_digest_unavailable')
   found[name]=digest
  else:raise EvidenceError('baseline_row_limit')
 if spec is None:raise EvidenceError('baseline_schema_unavailable')
 return found

def classify(missing,pem_matches,alias_hashes,trusted_overlap):
 pem=[p for p in missing if p.endswith('.pem')];aliases=[p for p in missing if re.fullmatch('[0-9a-f]{8}\\.[0-9]+',pathlib.Path(p).name)];matched=sum(pathlib.Path(p).name.split('.')[0] in alias_hashes for p in aliases);other=len(missing)-len(pem)-len(aliases);complete=len(pem)>0 and pem_matches==len(pem) and matched==len(aliases) and other==0 and trusted_overlap==0
 return {'state':'bounded_distrust_attribution' if complete else 'review_required','missing_old_paths':len(missing),'historical_pem_paths':len(pem),'historical_pem_bytes_matching_explicit_distrust':pem_matches,'old_hash_alias_paths':len(aliases),'alias_names_associated_with_verified_distrusted_certificates':matched,'other_old_paths':other,'distrusted_certificates_in_current_default_trust':trusted_overlap,'baseline_accepted':False}

def main():
 if os.geteuid()!=0:raise EvidenceError('root_required')
 packages=subprocess.run(['rpm','-V','ca-certificates','p11-kit-trust'],capture_output=True,text=True,timeout=30)
 if packages.returncode or packages.stdout.strip() or packages.stderr.strip():raise EvidenceError('trust_package_verification_failed')
 baseline=pathlib.Path('/var/lib/aide/aide.daemon.db.gz');before=hashlib.sha256(baseline.read_bytes()).hexdigest();triage=json.loads(pathlib.Path('/var/lib/daemon/integrity/triage-details.json').read_text());missing=[r['path'] for r in triage['entries'] if r['classification']=='unowned_or_multiple_owners' and r['path'].startswith('/etc/pki/') and not os.path.lexists(r['path'])];selected={p for p in missing if p.startswith('/etc/pki/ca-trust/extracted/pem/directory-hash/') and p.endswith('.pem')};expected=baseline_digests(baseline,selected);by_digest=collections.Counter(expected.values())
 with tempfile.TemporaryDirectory(prefix='daemon-trust-evidence-') as directory:raw=export_catalog(pathlib.Path(directory))
 blocks=re.findall(b'-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----',raw,re.S)
 if len(blocks)>2000:raise EvidenceError('catalog_count_excess')
 hashes=set();matched=set();verified_der=set()
 for block in blocks:
  digest=hashlib.sha512(block+b'\n').digest()
  if digest not in by_digest:continue
  der=ssl.PEM_cert_to_DER_cert(block.decode('ascii'));verified_der.add(der);matched.add(digest);q=subprocess.run(['openssl','x509','-noout','-subject_hash','-subject_hash_old'],input=block,capture_output=True,timeout=5);values=q.stdout.decode('ascii').splitlines()
  if q.returncode or len(values)!=2 or any(not re.fullmatch('[0-9a-f]{8}',v) for v in values):raise EvidenceError('certificate_alias_hash_unavailable')
  hashes.update(values)
 trusted=set(ssl.create_default_context().get_ca_certs(binary_form=True));out=classify(missing,sum(by_digest[d] for d in matched),hashes,len(verified_der&trusted));out.update(available=True,observed_at=time.time(),issues=[],source_aide_report=triage['summary']['report_date'],trust_package_bytes_verified=True,current_complete_distrust_certificates=len(blocks),selected_baseline_records=len(expected),no_persistent_export=True,default_trust_certificates=len(trusted))
 if hashlib.sha256(baseline.read_bytes()).hexdigest()!=before:raise EvidenceError('baseline_changed_during_review')
 out['original_baseline_unchanged']=True;out['limit']='Full original SHA-512 matches apply to the historical PEM bytes. Alias names are associated with those same certificates; historical symlink targets were not captured by this baseline. Native distrust export excludes issuer/serial-only entries. No trust or baseline is changed.';print(json.dumps(out))
if __name__=='__main__':main()
