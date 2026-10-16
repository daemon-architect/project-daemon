#!/usr/bin/python3
"""Category-scoped X3 importer: terminal-job cleanup, malware checks, atomic copies."""
import tempfile,argparse,fcntl,hashlib,json,os,pathlib,re,shutil,stat,subprocess,time,urllib.parse,urllib.request
VIDEO={'.mp4','.mkv','.avi','.mov','.m4v','.webm','.mpg','.mpeg','.ts','.m2ts','.wmv'}
CONFIG=pathlib.Path('/etc/daemon/x3-import.json');STATE=pathlib.Path('/var/lib/daemon/x3-import')
MAX_SCAN=2000*1024*1024
class BatchDeferred(Exception):pass
SCAN_FILES={}
SCAN_CACHE_PATH=None
BATCH_DEADLINE=float('inf')
class ScanBlocked(Exception):pass
class MalwareFound(Exception):pass
class FileChanged(ScanBlocked):pass
class ScannerUnavailable(Exception):pass
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def save(p,data):
 t=p.with_suffix('.tmp');t.write_text(json.dumps(data));t.chmod(0o600);t.replace(p)
def snapshot(p):
 s=p.stat();return (s.st_size,s.st_mtime_ns)
def files_under(p):
 if p.is_file() or p.is_symlink():return [p]
 out=[]
 for root,dirs,files in os.walk(p,followlinks=False):
  for d in list(dirs):
   q=pathlib.Path(root,d)
   if q.is_symlink():out.append(q);dirs.remove(d)
  out.extend(pathlib.Path(root,n) for n in files)
 return out
def source_path(raw,root):
 p=pathlib.Path(raw)
 if not p.is_absolute() or p.is_symlink():raise ValueError('Unsafe source path')
 q=p.resolve()
 if q==root or not q.is_relative_to(root):raise ValueError('Source outside completed-download boundary')
 if p!=q:raise ValueError('Source contains symlink or traversal')
 return q
def remove_file(p,report,reason):
 if p.exists() or p.is_symlink():
  size=p.lstat().st_size;p.unlink();report['deleted_files']+=1;report['deleted_bytes']+=size
  report['deletion_reasons'][reason]=report['deletion_reasons'].get(reason,0)+1
def remove_empty_dirs(root):
 if root.is_dir() and not root.is_symlink():
  for d,_,_ in os.walk(root,topdown=False,followlinks=False):
   try:pathlib.Path(d).rmdir()
   except OSError:pass
def is_video(p):
 if p.is_symlink() or not p.is_file() or p.suffix.lower() not in VIDEO:return False
 mime=subprocess.check_output(['/usr/bin/file','--brief','--mime-type',str(p)],text=True,timeout=20).strip()
 return mime.startswith('video/') or mime in {'application/ogg','application/vnd.rn-realmedia'}
def database_version():
 p=subprocess.run(['/usr/bin/clamscan','--version'],text=True,capture_output=True,timeout=15)
 db=list(pathlib.Path('/var/lib/clamav').glob('daily.c[vl]d'))
 if p.returncode or not db or time.time()-max(f.stat().st_mtime for f in db)>72*3600:raise ScanBlocked('Antivirus signatures missing or older than 72 hours')
 return p.stdout.strip()
def scan_identity(p):
 s=p.lstat()
 if not stat.S_ISREG(s.st_mode):raise FileChanged('Not a regular file')
 return [s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def remember_scan(p,identity,version,sha,cache):
 if SCAN_CACHE_PATH is not None:
  SCAN_FILES[str(p)]={'identity':identity,'version':version,'sha256':sha}
  save(SCAN_CACHE_PATH,cache)
  save(STATE/'file-progress.json',SCAN_FILES)
def scan(p,version,cache):
 if p.stat().st_size>MAX_SCAN:raise ScanBlocked('Video exceeds full-file antivirus scan limit; held outside Plex')
 identity=scan_identity(p);previous=SCAN_FILES.get(str(p),{})
 if previous.get('identity')==identity and previous.get('version')==version and cache.get(version+'|'+str(previous.get('sha256')))=='clean':return previous['sha256']
 if time.monotonic()>=BATCH_DEADLINE:raise BatchDeferred('Scan batch checkpointed; next run resumes remaining files')
 before=snapshot(p);sha=digest(p);key=version+'|'+sha
 if scan_identity(p)!=identity:raise FileChanged('Source changed during hashing')
 if cache.get(key)=='clean':
  remember_scan(p,identity,version,sha,cache);return sha
 proc=subprocess.run(['/usr/bin/clamscan','--no-summary','--infected','--alert-exceeds-max=yes','--max-filesize=2000M','--max-scansize=2000M','--max-scantime=0',str(p)],capture_output=True,text=True,timeout=1200)
 output=proc.stdout+proc.stderr
 if before!=snapshot(p):raise FileChanged('Source changed during malware scan')
 if proc.returncode==1:
  if 'Heuristics.Limits.Exceeded' in output:raise ScanBlocked('Antivirus scan limit reached; file not classified as malware')
  raise MalwareFound('Antivirus detection')
 if proc.returncode!=0:raise ScanBlocked('Antivirus scan failed')
 if re.search(r'\b(ERROR|WARNING)\b',output):raise ScanBlocked('Antivirus reported incomplete inspection')
 if scan_identity(p)!=identity:raise FileChanged('Source changed during inspection')
 cache[key]='clean';remember_scan(p,identity,version,sha,cache);return sha
def verify_scanner(version):
 global SCAN_CACHE_PATH,BATCH_DEADLINE
 saved_path,saved_deadline=SCAN_CACHE_PATH,BATCH_DEADLINE
 SCAN_CACHE_PATH=None;BATCH_DEADLINE=float('inf')
 try:
  with tempfile.NamedTemporaryFile(prefix='plex-scanner-health-') as t:
   t.write(b'Plex scanner health check: harmless plain text.\n');t.flush()
   scan(pathlib.Path(t.name),version,{})
 except Exception as e:raise ScannerUnavailable('Scanner self-check failed; cleanup paused') from None
 finally:SCAN_CACHE_PATH,BATCH_DEADLINE=saved_path,saved_deadline
def owned_marker(directory,key):
 marker=directory/'.daemon-x3.json'
 if directory.is_symlink() or not marker.is_file():return False
 try:return json.loads(marker.read_text()).get('job_key')==key
 except Exception:return False
def reusable_copy(dst,sha,size,saved,report):
 # A mounted filesystem may normalize chmod/ctime after a copy. Never trust
 # changed metadata alone: hash the complete destination and check stability.
 if dst.is_symlink() or not dst.is_file() or saved.get('sha256')!=sha:return False
 identity=scan_identity(dst)
 if identity[2]!=size:return False
 if saved.get('identity')==identity:return identity
 if time.monotonic()>=BATCH_DEADLINE:raise BatchDeferred('Copy verification checkpointed; next run resumes remaining files')
 actual=digest(dst)
 if scan_identity(dst)!=identity:raise FileChanged('Destination changed during checkpoint verification')
 if actual!=sha:return False
 report['revalidated_files']=report.get('revalidated_files',0)+1
 report['revalidated_bytes']=report.get('revalidated_bytes',0)+size
 return identity

def record_copy(stage_marker,stage_progress,key,rel,dst,sha,verified_identity=None):
 identity=scan_identity(dst)
 if verified_identity is not None and identity!=verified_identity:raise FileChanged('Destination changed before checkpoint commit')
 stage_progress[str(rel)]={'sha256':sha,'identity':identity}
 save(stage_marker,{'job_key':key,'files':stage_progress})
 save(STATE/'copy-progress.json',{'job_key':key,'verified_files':len(stage_progress),'updated_at':time.time()})

def process_job(j,root,target,report,version,cache,active_paths):
 key=hashlib.sha256(str(j['nzo_id']).encode()).hexdigest()[:24]
 source=source_path(j.get('storage',''),root)
 if any(source==p or source.is_relative_to(p) or p.is_relative_to(source) for p in active_paths):raise ScanBlocked('Source overlaps an active download')
 final=target/('usenet-'+key);review=target/('.x3-review-'+key)
 # Hide earlier imports until they meet the current antivirus policy.
 if final.exists():
  if not owned_marker(final,key):raise ScanBlocked('Destination is not owned by this importer')
  meta=json.loads((final/'.daemon-x3.json').read_text())
  if meta.get('security_version')!=version:
   if review.exists():raise ScanBlocked('Existing review directory requires reconciliation')
   final.rename(review)
 if not source.exists():
  if final.exists():report['already_imported']+=1
  else:report['already_removed']+=1
  return
 candidates=[];scan_holds=[]
 for p in files_under(source):
  if j['status']=='Failed':remove_file(p,report,'failed_job');continue
  if not is_video(p):remove_file(p,report,'non_video_or_archive');continue
  before_scan=snapshot(p)
  try:sha=scan(p,version,cache)
  except MalwareFound:
   remove_file(p,report,'antivirus_detection');report['malware_detections']+=1
   # Remove the corresponding old imported copy too, if owned.
   for base in [final,review]:
    if base.exists() and owned_marker(base,key):
     rel=pathlib.Path(p.name) if source.is_file() else p.relative_to(source);q=base/rel
     if q.is_file():remove_file(q,report,'antivirus_detection_imported_copy')
   continue
  except FileChanged as e:
   scan_holds.append(str(e));continue
  except (ScanBlocked,subprocess.TimeoutExpired) as e:
   verify_scanner(version)
   if snapshot(p)!=before_scan:scan_holds.append('File changed; cleanup deferred');continue
   rel=pathlib.Path(p.name) if source.is_file() else p.relative_to(source)
   remove_file(p,report,'failed_file_scan');report['failed_files']=report.get('failed_files',0)+1
   for base in [final,review]:
    if base.exists() and owned_marker(base,key):
     q=base/rel
     if q.is_file() and not q.is_symlink():remove_file(q,report,'failed_file_imported_copy')
   continue
  candidates.append((p,sha))
 remove_empty_dirs(source)
 if scan_holds:raise ScanBlocked('; '.join(sorted(set(scan_holds))))
 if not candidates:
  for base in [final,review]:
   if base.exists() and owned_marker(base,key):shutil.rmtree(base)
  report['cleaned_jobs']+=1;return
 if final.exists():
  meta=json.loads((final/'.daemon-x3.json').read_text());expected={str(pathlib.Path(p.name) if source.is_file() else p.relative_to(source)):sha for p,sha in candidates}
  if {f['path']:f['sha256'] for f in meta['files']}==expected and all((final/f['path']).is_file() and (final/f['path']).stat().st_size==f['size'] for f in meta['files']):report['already_imported']+=1;return
  raise ScanBlocked('Existing imported content differs; no overwrite')
 needed=sum(p.stat().st_size for p,_ in candidates)
 if shutil.disk_usage(target).free<needed+2*1024**3:raise ScanBlocked('Insufficient free space')
 stage=target/('.x3-partial-'+key)
 stage_marker=stage/'.daemon-stage.json'
 if stage.exists():
  if stage.is_symlink():raise ValueError('Unsafe staging path')
  if not stage_marker.exists() or json.loads(stage_marker.read_text()).get('job_key')!=key:
   shutil.rmtree(stage)
 if not stage.exists():
  stage.mkdir(mode=0o755);stage.chmod(0o755)
  stage_marker.write_text(json.dumps({'job_key':key}))
 stage_progress=json.loads(stage_marker.read_text()).get('files',{})
 preserve_stage=False
 try:
  manifest=[]
  for src,sha in candidates:
   before=snapshot(src);rel=pathlib.Path(src.name) if source.is_file() else src.relative_to(source);dst=stage/rel;dst.parent.mkdir(parents=True,exist_ok=True)
   saved=stage_progress.get(str(rel),{})
   reusable=reusable_copy(dst,sha,before[0],saved,report)
   if reusable and saved.get('identity')!=reusable:record_copy(stage_marker,stage_progress,key,rel,dst,sha,reusable)
   if not reusable:
    if time.monotonic()>=BATCH_DEADLINE:raise BatchDeferred('Copy batch checkpointed; next run resumes remaining files')
    if dst.exists() or dst.is_symlink():dst.unlink()
    with src.open('rb') as inp,dst.open('xb') as out:
     shutil.copyfileobj(inp,out,4*1024*1024);out.flush();os.fsync(out.fileno())
    if before!=snapshot(src) or digest(dst)!=sha:raise ScanBlocked('Copy changed or hash verification failed')
    dst.chmod(0o644)
    record_copy(stage_marker,stage_progress,key,rel,dst,sha)
    report['copied_files']=report.get('copied_files',0)+1
    report['copied_bytes']=report.get('copied_bytes',0)+before[0]
   manifest.append({'path':str(rel),'size':before[0],'sha256':sha})
  for p in stage.rglob('*'):
   if p.is_dir():p.chmod(0o755)
  (stage/'.daemon-x3.json').write_text(json.dumps({'job_key':key,'security_version':version,'copied_at':time.time(),'files':manifest}))
  stage_marker.unlink()
  stage.rename(final);report['copied']+=1
  if review.exists() and owned_marker(review,key):shutil.rmtree(review)
 except BatchDeferred:
  preserve_stage=True;raise
 finally:
  if stage.exists() and not preserve_stage:shutil.rmtree(stage)
def main():
 global SCAN_CACHE_PATH,SCAN_FILES,BATCH_DEADLINE
 c=json.loads(CONFIG.read_text());STATE.mkdir(parents=True,mode=0o700,exist_ok=True)
 lock=(STATE/'lock').open('a')
 try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 except BlockingIOError:
  print(json.dumps({'state':'deferred','reason':'X3 library inspection in progress; timer will retry'}));return 0
 root=pathlib.Path(c['source_root']).resolve(strict=True);target=pathlib.Path(c['destination']).resolve(strict=True)
 if not os.path.ismount('/srv/media') or not os.path.ismount('/srv/downloads'):raise RuntimeError('Required mount unavailable')
 import sys
 sys.path.insert(0,'/usr/local/lib/daemon')
 from sab_snapshot import request as sab_request
 def api(mode,extra=None):return sab_request(c,mode,extra)
 # Prevent catalogued anime from entering X3 when submitted with the wrong category.
 import xml.etree.ElementTree as ET
 sonarr=ET.parse('/var/lib/media-automation/sonarr/config.xml').getroot()
 sonarr_url='http://127.0.0.1:'+sonarr.findtext('Port')+(sonarr.findtext('UrlBase') or '')+'/api/v3/series'
 with urllib.request.urlopen(urllib.request.Request(sonarr_url,headers={'X-Api-Key':sonarr.findtext('ApiKey')}),timeout=10) as response:
  anime_series=[s for s in json.load(response) if s.get('seriesType')=='anime']
 def normalized(value):return re.sub(r'[^a-z0-9]+',' ',str(value).lower()).strip()
 anime_names={normalized(s['title']) for s in anime_series}
 anime_names.update(normalized(a.get('title','')) for s in anime_series for a in s.get('alternateTitles',[]))
 anime_names={n for n in anime_names if len(n)>=5}
 history=api('history');queue=api('queue');active_ids={j['nzo_id'] for j in queue['slots']}
 # Resume imports whose SAB history was archived before source reclamation finished.
 known={j['nzo_id'] for j in history['slots']}
 for receipt in pathlib.Path('/var/lib/daemon/x3-reclaim').glob('job-*.json'):
  rec=json.loads(receipt.read_text())
  if rec.get('state') in ('verified','archived') and rec.get('job') not in known:
   rows=api('history',{'nzo_ids':rec['job'],'archive':1})['slots']
   history['slots'].extend(rows);known.update(j['nzo_id'] for j in rows)
 jobs=[j for j in history['slots'] if str(j.get('category','')).lower()=='x3' and j.get('status') in {'Completed','Failed'} and j['nzo_id'] not in active_ids]
 progressfile=STATE/'job-progress.json'
 progress=json.loads(progressfile.read_text()) if progressfile.exists() else {}
 jobs.sort(key=lambda j:progress.get(hashlib.sha256(str(j['nzo_id']).encode()).hexdigest()[:24],0))
 active_paths=[]
 for j in history['slots']+queue['slots']:
  if j.get('nzo_id') in active_ids or j.get('status') not in {'Completed','Failed'}:
   try:active_paths.append(source_path(j.get('storage',''),root))
   except ValueError:pass
 version=database_version();verify_scanner(version);cachefile=STATE/'scan-cache.json';cache=json.loads(cachefile.read_text()) if cachefile.exists() else {}
 report={'checked_at':time.time(),'state':'running','eligible':len(jobs),'copied':0,'already_imported':0,'already_removed':0,'cleaned_jobs':0,'deleted_files':0,'deleted_bytes':0,'deletion_reasons':{},'malware_detections':0,'held':[],'scanner':version,'active_jobs_excluded':len(active_ids),'failed_jobs_deleted':0}
 SCAN_CACHE_PATH=cachefile
 file_progress=STATE/'file-progress.json'
 SCAN_FILES=json.loads(file_progress.read_text()) if file_progress.exists() else {}
 batch_started=time.monotonic();BATCH_DEADLINE=batch_started+120;processed=0
 save(STATE/'current.json',report)
 for j in jobs:
  key=hashlib.sha256(str(j['nzo_id']).encode()).hexdigest()[:24]
  try:
   job_title=' '+normalized(j.get('name',''))+' '
   if any(' '+n+' ' in job_title for n in anime_names):raise ScanBlocked('Catalogued anime belongs in Sonarr / Anime; X3 import and cleanup blocked')
   if j['status']=='Failed':
    current=api('history',{'nzo_ids':j['nzo_id']})['slots'];queued={x['nzo_id'] for x in api('queue')['slots']}
    if len(current)!=1 or current[0].get('category','').lower()!='x3' or current[0].get('status')!='Failed' or j['nzo_id'] in queued:raise ScanBlocked('Failed job changed state; cleanup deferred')
    result=api('history',{'name':'delete','value':j['nzo_id'],'del_files':1,'archive':0})
    if not result.get('status'):raise ScanBlocked('SABnzbd failed-job cleanup was not acknowledged')
    report['failed_jobs_deleted']+=1
   else:process_job(j,root,target,report,version,cache,active_paths)
  except BatchDeferred as e:
   report['batch_limited']=True;report['resume_reason']=str(e)
   save(cachefile,cache);save(progressfile,progress)
   break
  except ScannerUnavailable:raise
  except Exception as e:report['held'].append({'job_key':key,'reason':str(e) if isinstance(e,(ScanBlocked,ValueError)) else type(e).__name__})
  progress[key]=time.time();processed+=1
  report['processed_jobs']=processed;report['remaining_jobs']=len(jobs)-processed
  save(cachefile,cache);save(progressfile,progress);save(STATE/'current.json',report)
  if processed>=8 or time.monotonic()-batch_started>=120:
   report['batch_limited']=processed<len(jobs);break
 report['state']='attention' if report['held'] else 'healthy';report['finished_at']=time.time();save(STATE/'current.json',report)
 with (STATE/'runs.jsonl').open('a') as log:log.write(json.dumps(report)+'\n')
 print(json.dumps(report));return 0
if __name__=='__main__':
 try:raise SystemExit(main())
 except Exception as e:
  data={'state':'failed','checked_at':time.time(),'reason':str(e) if isinstance(e,ScanBlocked) else type(e).__name__}
  if STATE.exists():save(STATE/'current.json',data)
  print(json.dumps(data));raise SystemExit(1)
