"""Fresh local comparison against recent retained publisher references; no network fetch or writes."""
import collections,hashlib,json,math,os,pathlib,re,runpy,stat,time
WORKER=pathlib.Path('/usr/local/sbin/daemon-media-provenance')
WORKER_SHA256='a2b4920fc2376b2fee3f2c829c351e706ed4bf8a00ff0147cb4dd4058465fd82'
ROOT=pathlib.Path('/var/lib/daemon/app-provenance')
APPS=('Sonarr','Radarr','Prowlarr')
class Review(ValueError):pass

def validate_reference(summary,app,version,now):
 if not isinstance(summary,dict) or app not in APPS or summary.get('app')!=app:raise Review('reference_identity_invalid')
 stamp=summary.get('observed_at');parts=summary.get('version_components');digest=summary.get('publisher_sha256')
 if type(stamp) not in [int,float] or not math.isfinite(stamp) or not 0<=now-stamp<=48*3600:raise Review('reference_stale_or_future')
 if not isinstance(parts,list) or len(parts)!=4 or any(type(x) is not int or x<0 for x in parts) or '.'.join(map(str,parts))!=version:raise Review('reference_version_changed')
 if summary.get('reference_antivirus_passed') is not True or summary.get('baseline_changed') is not False:raise Review('reference_acceptance_missing')
 if not isinstance(digest,str) or not re.fullmatch('[0-9a-f]{64}',digest):raise Review('reference_digest_invalid')
 return digest

def partition(app,rows):
 if app not in APPS or not isinstance(rows,list) or not rows or len(rows)>20000:raise Review('comparison_inventory_invalid')
 counts=collections.Counter({k:0 for k in ['runtime_matches','updater_matches','runtime_missing','updater_missing','different','unreadable','unexpected']});seen=set()
 for row in rows:
  if not isinstance(row,dict):raise Review('comparison_schema_invalid')
  path=row.get('relative_path');state=row.get('state')
  if not isinstance(path,str) or not path or len(path)>4096 or path.startswith('/') or '\\' in path or '\x00' in path or any(x in ['.','..',''] for x in path.split('/')) or path in seen:raise Review('comparison_path_invalid')
  if state not in ['matches','missing','different','unreadable','unexpected']:raise Review('comparison_state_invalid')
  seen.add(path);updater=path.startswith(app+'.Update/')
  key=('updater_' if updater else 'runtime_')+state if state in ['matches','missing'] else state;counts[key]+=1
 runtime_ok=counts['runtime_matches']>0 and not any(counts[k] for k in ['runtime_missing','different','unreadable','unexpected'])
 state='all_files_match_reference' if runtime_ok and counts['updater_missing']==0 else 'runtime_matches_updater_review' if runtime_ok else 'review_required'
 return {'state':state,'counts':dict(counts),'runtime_files_match_reference':runtime_ok,'baseline_accepted':False}

def protected(path,limit,uid=0):
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 with os.fdopen(fd,'rb') as f:
  s=os.fstat(f.fileno())
  if not stat.S_ISREG(s.st_mode) or s.st_uid!=uid or s.st_mode&0o022 or not 0<s.st_size<=limit:raise Review('unsafe_reference_file')
  raw=f.read(limit+1);after=os.fstat(f.fileno());current=path.lstat()
 ident=lambda x:(x.st_dev,x.st_ino,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
 if len(raw)>limit or ident(s)!=ident(after) or ident(after)!=ident(current):raise Review('reference_changed_during_read')
 return raw

def audit(ns,app):
 version,uid,gid,root=ns['runtime'](app);old=json.loads(protected(ROOT/(app+'-details.json'),32*1024**2))['summary'];digest=validate_reference(old,app,version,time.time());artifact=ROOT/'cache'/(digest+'.tar.gz');raw=protected(artifact,ns['MAX_ARCHIVE']);
 if hashlib.sha256(raw).hexdigest()!=digest:raise Review('retained_reference_digest_mismatch')
 del raw
 before=ns['identity'](artifact.lstat());manifest=ns['archive_manifest'](artifact,app);counts,rows=ns['compare'](root,manifest);out=partition(app,rows)
 if before!=ns['identity'](artifact.lstat()) or ns['runtime'](app)[0]!=version:raise Review('application_or_reference_changed')
 out.update(app=app,observed_at=time.time(),version_components=list(map(int,version.split('.'))),reference_observed_at=old['observed_at'],reference_mode='retained_publisher_digest',historical_reference_scan_passed=True,fresh_antivirus_scan_performed=False,installed_counts=counts)
 return out

def main():
 if os.geteuid()!=0:raise Review('root_required')
 if hashlib.sha256(protected(WORKER,1024**2)).hexdigest()!=WORKER_SHA256:raise Review('publisher_worker_changed')
 ns=runpy.run_path(str(WORKER),run_name='cached_reference_readonly');baseline=pathlib.Path('/var/lib/aide/aide.daemon.db.gz');before=ns['file_digest'](baseline);results=[]
 for app in APPS:
  try:results.append(audit(ns,app))
  except Exception as e:results.append({'app':app,'state':'unavailable','reason':str(e) if isinstance(e,Review) else type(e).__name__,'observed_at':time.time(),'baseline_accepted':False})
 if ns['file_digest'](baseline)!=before:raise Review('original_baseline_changed')
 print(json.dumps({'available':True,'observed_at':time.time(),'state':'review_required' if any(x['state']!='all_files_match_reference' for x in results) else 'bounded_reference_matches','issues':[],'applications':results,'original_baseline_unchanged':True,'network_requests':'loopback_status_only','download_performed':False,'files_changed':False,'limit':'Retained publisher references are at most48 hours old. This fresh byte comparison is not a new antivirus scan, full AIDE scan, baseline acceptance or malware-absence certificate. Updater-only omissions remain review findings.'}))
if __name__=='__main__':main()
