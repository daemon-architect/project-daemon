#!/usr/bin/python3
"""ExecCondition for the existing reference owner; no installs or bypasses."""
import collections,datetime,fcntl,hashlib,json,os,pathlib,re,runpy,stat,subprocess,time
ROOT=pathlib.Path('/var/lib/daemon/app-provenance')
WORKER=pathlib.Path('/usr/local/sbin/daemon-media-provenance')
WORKER_SHA='a2b4920fc2376b2fee3f2c829c351e706ed4bf8a00ff0147cb4dd4058465fd82'
APPS={'Sonarr','Radarr','Prowlarr'}
RETRY={'antivirus_signatures_stale','resource_capacity_unavailable','protected_reference_fetch_unavailable'}
MAX_AGE=22*3600
COOLDOWN=2*3600
BUDGET=3
class Invalid(ValueError):pass

def read(path,limit):
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 with os.fdopen(fd,'rb') as f:
  s=os.fstat(f.fileno())
  if not stat.S_ISREG(s.st_mode) or s.st_uid!=0 or s.st_mode&0o022 or not 0<s.st_size<=limit:raise Invalid('unsafe_input')
  b=f.read(limit+1);a=os.fstat(f.fileno())
 ident=lambda x:(x.st_dev,x.st_ino,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
 if len(b)>limit or ident(s)!=ident(a) or ident(a)!=ident(path.lstat()):raise Invalid('changed_input')
 return b

def decision(snapshot,attempts,now,signature_age,free_memory,free_disk):
 rows=snapshot.get('apps')
 if snapshot.get('schema_version')!=1 or not isinstance(rows,list) or len(rows)!=3 or {r.get('app') for r in rows}!=APPS:raise Invalid('invalid_reference_scope')
 for r in rows:
  at=r.get('observed_at')
  if type(at) not in [int,float] or not 0<=at<=now:raise Invalid('invalid_reference_time')
  if r.get('state') not in ['unavailable','matches_reference','review_required']:raise Invalid('unknown_reference_state')
 if any(r['state']=='unavailable' and r.get('reason') not in RETRY for r in rows):return 'blocked_security_review'
 need=any(r['state']=='unavailable' for r in rows) or any(now-r['observed_at']>=MAX_AGE for r in rows)
 if not need:return 'evidence_current'
 if type(signature_age) not in [int,float] or not 0<=signature_age<=48*3600:return 'waiting_signatures'
 if free_memory<2560*1024**2 or free_disk<4*1024**3:return 'waiting_resources'
 if not isinstance(attempts,list) or len(attempts)>64 or any(type(t) not in [int,float] or not 0<=t<=now for t in attempts):raise Invalid('invalid_attempt_history')
 recent=[t for t in attempts if now-t<86400]
 if len(recent)>=BUDGET:return 'retry_budget'
 if attempts and now-max(attempts)<COOLDOWN:return 'retry_cooldown'
 return 'ready'

def atomic(path,data):
 p=path.with_suffix('.pending')
 with p.open('w') as f:json.dump(data,f);f.flush();os.fsync(f.fileno())
 p.chmod(0o600);p.replace(path)

def main():
 now=time.time();out={'schema':'daemon.reference-readiness.v1','available':False,'observed_at':now,'state':'unavailable','baseline_accepted':False,'attempt_budget_per_24h':BUDGET,'retry_cooldown_seconds':COOLDOWN,'signature_age_limit_seconds':48*3600,'refresh_after_seconds':MAX_AGE,'apps':[]}
 try:
  assert os.geteuid()==0
  st=ROOT.lstat()
  if not stat.S_ISDIR(st.st_mode) or st.st_uid!=0 or stat.S_IMODE(st.st_mode)!=0o700:raise Invalid('unsafe_state_root')
  if hashlib.sha256(read(WORKER,1024**2)).hexdigest()!=WORKER_SHA:raise Invalid('unreviewed_worker')
  with (ROOT/'readiness.lock').open('a') as lock:
   fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);snap=json.loads(read(ROOT/'current.json',1024**2));attempt_path=ROOT/'readiness-attempts.json'
   history=json.loads(read(attempt_path,16384)) if attempt_path.exists() else []
   q=subprocess.run(['clamscan','--version'],capture_output=True,text=True,timeout=20);parts=q.stdout.strip().split('/');age=None
   if q.returncode==0:
    try:age=(datetime.datetime.now()-datetime.datetime.strptime(parts[2],'%a %b %d %H:%M:%S %Y')).total_seconds()
    except (IndexError,ValueError):pass
   mem=dict(l.split(':',1) for l in pathlib.Path('/proc/meminfo').read_text().splitlines());free=int(mem['MemAvailable'].split()[0])*1024;disk=__import__('shutil').disk_usage(ROOT).free
   state=decision(snap,history,now,age,free,disk);out.update(available=True,state=state,signature_age_seconds=age,memory_available_bytes=free,disk_available_bytes=disk,apps=[{'app':r['app'],'state':r['state'],'observed_at':r['observed_at'],'reason':r.get('reason') if r.get('reason') in RETRY else None} for r in snap['apps']])
   if state=='ready':
    ns=runpy.run_path(str(WORKER),run_name='dependency_readiness_only')
    for app in sorted(APPS):
     _,uid,_,_=ns['runtime'](app);ns['guard'](uid)
    # Avoid consuming a retry while a separately invoked audit owns its lock.
    with (ROOT/'lock').open('a') as owner:
     fcntl.flock(owner,fcntl.LOCK_EX|fcntl.LOCK_NB)
    history=[t for t in history if now-t<=7*86400]+[now];atomic(attempt_path,history);out['attempt_recorded']=True
   out['recent_attempts']=sum(now-t<86400 for t in history);atomic(ROOT/'readiness-current.json',out)
 except Exception as e:
  out.update(available=False,state='unavailable',error=str(e) if isinstance(e,Invalid) else type(e).__name__)
  try:atomic(ROOT/'readiness-current.json',out)
  except OSError:pass
  print(json.dumps({'state':out['state'],'error':out.get('error')}));return 255
 print(json.dumps({'state':out['state'],'attempt_recorded':out.get('attempt_recorded',False)}));return 0 if out['state']=='ready' else 1
if __name__=='__main__':raise SystemExit(main())
