#!/usr/bin/python3
"""Local bounded recovery and read-only inventory for Plex staging."""
import collections,fcntl,hashlib,json,os,pathlib,subprocess,sys,time
STATE=pathlib.Path('/var/lib/daemon/staging-supervisor')
UNITS={'import':'daemon-x3-import','cleanup':'daemon-x3-reclaim'}
LIMIT=3;WINDOW=3600;COOLDOWN=600

def read(p,default=None):
 try:return json.loads(pathlib.Path(p).read_text())
 except (OSError,ValueError):return {} if default is None else default

def save(p,d):
 t=p.with_suffix('.tmp');t.write_text(json.dumps(d));t.chmod(0o600);t.replace(p)

def props(unit):
 r=subprocess.run(['systemctl','show',unit,'-p','LoadState','-p','ActiveState','-p','Result','-p','ActiveEnterTimestampMonotonic'],text=True,capture_output=True,check=True,timeout=8)
 return dict(x.split('=',1) for x in r.stdout.splitlines() if '=' in x)

def decision(p,timer,stamp,attempts,now,mounts):
 if not mounts:return 'blocked','Required storage mount is unavailable; recovery is held.'
 if p.get('LoadState')!='loaded':return 'blocked','Worker is not installed.'
 if timer.get('ActiveState')!='active':return 'disabled','Scheduling is disabled; automatic recovery preserves that choice.'
 if p.get('ActiveState') in ('active','activating','deactivating'):return 'running','Worker is active; its native timeout remains responsible for stopping it.'
 failed=p.get('ActiveState')=='failed' or p.get('Result') not in (None,'success')
 stale=not stamp or now-stamp>2400
 if not failed and not stale:return 'healthy','Scheduled processing is current.'
 recent=[x for x in attempts if 0<=now-x<WINDOW]
 if len(recent)>=LIMIT:return 'limited','Three recovery attempts in one hour; automatic retries are held.'
 if recent and now-max(recent)<COOLDOWN:return 'cooldown','Waiting ten minutes between recovery attempts.'
 return 'retry','Worker failed or has no recent observation; starting a bounded recovery attempt.'

def usage(path):
 r=subprocess.run(['du','-s','-B1','--',path],capture_output=True,text=True,timeout=45,check=True)
 return int(r.stdout.split()[0])

def inventory(now):
 c=read('/etc/daemon/x3-import.json');root=pathlib.Path(c['source_root']).resolve(strict=True);target=pathlib.Path(c['destination']).resolve(strict=True)
 out={'observed_at':now,'scope':'X3 job details; directory totals cover all download categories','incomplete_bytes':usage('/srv/downloads/usenet/incomplete'),'complete_bytes':usage('/srv/downloads/usenet/complete')}
 sys.path.insert(0,'/usr/local/lib/daemon');from sab_snapshot import request
 h=request(c,'history');q=request(c,'queue');active={x['nzo_id'] for x in q['slots']};rows=[];pending_bytes=0;pending_jobs=0;receipt_states=collections.Counter()
 for p in pathlib.Path('/var/lib/daemon/x3-reclaim').glob('job-*.json'):
  r=read(p);receipt_states[r.get('state','unknown')]+=1
  if r.get('state') in ('verified','archived') and not any(j.get('nzo_id')==r.get('job') for j in h['slots']):
   h['slots'].append({'nzo_id':r['job'],'storage':r.get('source',''),'category':'x3','status':'Completed'})
 for job in h['slots']:
  if str(job.get('category','')).lower()!='x3' or job.get('status') not in ('Completed','Failed') or job.get('nzo_id') in active:continue
  key=hashlib.sha256(str(job['nzo_id']).encode()).hexdigest()[:24]
  raw=pathlib.Path(job.get('storage',''))
  if not raw.is_absolute() or raw.is_symlink() or raw.resolve()!=raw or raw==root or not raw.is_relative_to(root) or not raw.exists():continue
  meta=read(target/('usenet-'+key)/'.daemon-x3.json');owned=meta.get('job_key')==key
  estimate=sum(max(0,int(f.get('size',0))) for f in meta.get('files',[])) if owned else 0
  if owned:pending_bytes+=estimate;pending_jobs+=1
  rows.append({'job_key':key,'name':''.join(x for x in raw.name if x.isprintable())[:180],'status':'Awaiting verified cleanup' if owned else 'Awaiting security check / import','imported_manifest':owned})
 out.update(jobs=rows[:1000],job_count=len(rows),job_limit=1000,imported_pending_jobs=pending_jobs,imported_pending_bytes_estimate=pending_bytes,receipt_states=dict(receipt_states),state='healthy')
 return out

def main():
 STATE.mkdir(parents=True,mode=0o700,exist_ok=True);lock=(STATE/'lock').open('a')
 try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 except BlockingIOError:return
 now=time.time();prior=read(STATE/'internal.json');attempts=prior.get('attempts',{});history=prior.get('events',[])
 report={'observed_at':now,'state':'healthy','workers':{},'interval_seconds':60,'retry_limit':LIMIT,'retry_window_seconds':WINDOW,'cooldown_seconds':COOLDOWN}
 mounts=all(os.path.ismount(p) for p in ['/srv/media','/srv/downloads']);report['mounts_ready']=mounts
 for name,unit in UNITS.items():
  current=read('/var/lib/daemon/'+unit.removeprefix('daemon-')+'/current.json');p=props(unit);timer=props(unit+'.timer');stamp=current.get('finished_at') or current.get('checked_at') or current.get('observed_at',0)
  entries=[x for x in attempts.get(name,[]) if 0<=now-x<WINDOW];attempts[name]=entries
  state,reason=decision(p,timer,0 if prior.get('progress_stalled') else stamp,entries,now,mounts)
  if state=='retry':
   # Save attempt before invoking systemd, including failed/unacknowledged starts.
   entries.append(now);save(STATE/'internal.json',{**prior,'attempts':attempts,'events':history[-99:]})
   r=subprocess.run(['systemctl','start','--no-block',unit+'.service'],capture_output=True,text=True,timeout=10)
   state='recovering' if r.returncode==0 else 'blocked';reason='Recovery start accepted; completion is not yet confirmed.' if r.returncode==0 else 'Recovery start failed; the next retry remains rate limited.'
   history.append({'at':now,'worker':name,'event':state,'detail':reason})
  held=current.get('held',[])
  if held and state=='healthy':state='attention';reason=str(held[0].get('reason','Files are held for review.'))[:240]
  report['workers'][name]={'state':state,'reason':reason,'last_observation':stamp,'worker_state':p.get('ActiveState'),'worker_result':p.get('Result'),'timer_active':timer.get('ActiveState')=='active','attempts_last_hour':len(entries),'held':held[:100]}
  previous=prior.get('workers',{}).get(name)
  if previous!=state:history.append({'at':now,'worker':name,'event':state,'detail':reason})
 inv=read(STATE/'inventory.json')
 if mounts and (now-inv.get('observed_at',0)>=300 or inv.get('job_limit')!=1000):
  try:inv=inventory(now);save(STATE/'inventory.json',inv)
  except Exception as e:inv={**inv,'state':'unavailable','error':'Inventory could not be refreshed: '+type(e).__name__};save(STATE/'inventory.json',inv)
 report['inventory']=inv
 try:
  if not mounts:raise OSError('mounts')
  v=os.statvfs('/srv/downloads');report['storage']={'free_bytes':v.f_bavail*v.f_frsize,'total_bytes':v.f_blocks*v.f_frsize,'used_bytes':(v.f_blocks-v.f_bfree)*v.f_frsize,'reserved_bytes':(v.f_bfree-v.f_bavail)*v.f_frsize}
 except OSError:report['storage']={'available':False}
 runs=[]
 for name in ['x3-import','x3-reclaim']:
  p=pathlib.Path('/var/lib/daemon')/name/'runs.jsonl'
  if p.exists():
   with p.open('rb') as f:
    f.seek(max(0,p.stat().st_size-128*1024));lines=f.read().splitlines()[-40:]
   for line in lines:
    try:
     d=json.loads(line);runs.append({'at':d.get('finished_at',d.get('observed_at',d.get('checked_at',0))),'worker':name,'event':'batch','state':d.get('state'),'copied':d.get('copied',0),'removed_bytes':d.get('bytes',0) if d.get('mode')=='apply' else d.get('deleted_bytes',0),'removed_files':d.get('files',0) if d.get('mode')=='apply' else d.get('deleted_files',0),'held':len(d.get('held',[])),'checkpointed':d.get('batch_limited',False)})
    except (ValueError,TypeError):pass
 checkpoint=pathlib.Path('/var/lib/daemon/x3-import/file-progress.json')
 copy_checkpoint=pathlib.Path('/var/lib/daemon/x3-import/copy-progress.json')
 signature=[checkpoint.stat().st_mtime_ns if checkpoint.exists() else 0,copy_checkpoint.stat().st_mtime_ns if copy_checkpoint.exists() else 0,inv.get('receipt_states',{}).get('reclaimed',0)]
 last_progress=now if signature!=prior.get('progress_signature') else prior.get('last_progress_at',now)
 stalled=bool(inv.get('job_count',0)) and now-last_progress>3600
 report['progress']={'last_progress_at':last_progress,'stalled':stalled,'detail':'No new scan/copy checkpoint or reclaimed job for over one hour; bounded recovery will recheck idle workers.' if stalled else 'Scan/copy checkpoints and reclaimed jobs are monitored for progress.'}
 report['events']=sorted(history[-100:]+runs,key=lambda x:x.get('at',0),reverse=True)[:100]
 bad={'blocked','limited','disabled','attention'}
 if stalled or any(w['state'] in bad for w in report['workers'].values()) or inv.get('state')!='healthy':report['state']='attention'
 save(STATE/'internal.json',{'attempts':attempts,'events':history[-100:],'workers':{k:v['state'] for k,v in report['workers'].items()},'progress_signature':signature,'last_progress_at':last_progress,'progress_stalled':stalled});save(STATE/'current.json',report)
 print(json.dumps({'state':report['state'],'workers':{k:v['state'] for k,v in report['workers'].items()}}))
if __name__=='__main__':main()
