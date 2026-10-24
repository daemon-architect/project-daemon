#!/usr/bin/python3
"""Guarded removal of confirmed, stable, unmanaged media absent from Plex."""
import fcntl,hashlib,json,os,pathlib,stat,subprocess,sys,time,urllib.request,xml.etree.ElementTree as ET
ROOT=pathlib.Path('/srv/media');STATE=pathlib.Path('/var/lib/daemon/plex-orphan-cleanup')
EXT={'.mkv','.mp4','.avi','.mov','.m4v','.mpg','.mpeg','.ts','.m2ts','.wmv','.webm'}
AGE=48*3600;GRACE=24*3600;MAX_FILES=50000;MAX_REMOVE=10;MAX_BYTES=100*1024**3

def identity(st):return [st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns,st.st_nlink]
def eligible(previous,current,now,scanned):
 return bool(previous and previous.get('identity')==current and now-previous.get('first_seen',now)>=GRACE and scanned>=previous.get('first_seen',now) and now-max(current[3],current[4])/1e9>=AGE and current[5]==1)
def managed_paths():
 protected=set()
 for app in ('radarr','sonarr'):
  cfg=ET.parse('/var/lib/media-automation/'+app+'/config.xml').getroot();base='http://127.0.0.1:'+cfg.findtext('Port')+(cfg.findtext('UrlBase') or '')+'/api/v3/'
  def api(path):
   with urllib.request.urlopen(urllib.request.Request(base+path,headers={'X-Api-Key':cfg.findtext('ApiKey')}),timeout=15) as r:return json.load(r)
  commands=api('command');assert not any(x.get('status') in ('started','queued') and any(w in str(x.get('name','')).lower() for w in ('import','refresh','rescan')) for x in commands),'Catalog processing active'
  queue=api('queue?page=1&pageSize=1');assert queue.get('totalRecords')==0,'Download/import queue not idle'
  items=api('movie' if app=='radarr' else 'series');assert isinstance(items,list) and len(items)<=5000,'Catalog incomplete'
  for item in items:
   files=[item.get('movieFile',{})] if app=='radarr' else api('episodefile?seriesId='+str(int(item['id'])))
   for f in files:
    raw=f.get('path') or (str(pathlib.Path(item['path'])/f['relativePath']) if f.get('relativePath') else None)
    if raw:
     p=pathlib.Path(raw)
     if p.is_relative_to(ROOT):protected.add(str(p.relative_to(ROOT)))
 return protected

def active_workers():
 p=subprocess.run(['systemctl','list-units','--type=service','--state=running,activating','--no-legend','--plain'],capture_output=True,text=True,check=True)
 return any(any(w in line.split()[0] for w in ('-import.','-reclaim.','-library-safety.')) for line in p.stdout.splitlines() if line.split())
def open_files():
 found=set()
 for p in pathlib.Path('/proc').glob('[0-9]*/fd/*'):
  try:s=p.stat();found.add((s.st_dev,s.st_ino))
  except (FileNotFoundError,ProcessLookupError):pass
  except PermissionError:raise RuntimeError('Open-file inspection unavailable')
 return found

def main():
 STATE.mkdir(parents=True,exist_ok=True,mode=0o700)
 with (STATE/'lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);now=time.time();v=json.load(sys.stdin)
  report={'observed_at':now,'state':'held','removed_files':0,'removed_bytes':0,'freed_bytes':0,'candidates':0,'eligible_files':0,'grace_hours':24,'minimum_file_age_hours':48}
  try:
   assert v.get('complete') is True and 0<=now-v['observed_at']<120,'Plex inventory expired or incomplete'
   assert os.path.ismount(ROOT) and not ROOT.is_symlink() and os.access(ROOT,os.W_OK),'Writable media mount unavailable'
   assert not active_workers(),'Media processing active'
   assert v.get('indexed'),'Empty Plex inventory cannot authorize deletion'
   checkpoint=STATE/'indexed-count.json';prior_count=json.loads(checkpoint.read_text()).get('count',0) if checkpoint.exists() else 0
   assert not prior_count or len(v['indexed'])>=prior_count*0.8,'Plex inventory shrank unexpectedly; deletion held'
   protected=managed_paths()|set(v['indexed']);opened=open_files();roots={}
   for section in v['sections']:
    for rel in section['roots']:
     q=pathlib.PurePosixPath(rel);assert not q.is_absolute() and '..' not in q.parts and q.parts,'Invalid library root'
     path=ROOT/q;assert path.is_dir() and path.resolve()==path,'Library path unavailable'
     roots[str(q)]=min(roots.get(str(q),section['scanned_at']),section['scanned_at'])
   assert roots,'No verified library roots'
   prev_path=STATE/'candidates.json';previous=json.loads(prev_path.read_text()) if prev_path.exists() else {};current={};todo=[];count=0
   volumes={};seen=set()
   for rel,scanned in roots.items():
    root=ROOT/rel;dev=root.stat().st_dev;fs=os.statvfs(root);volumes.setdefault(dev,{'path':str(root),'before':fs.f_bavail*fs.f_frsize})
    for directory,dirs,names in os.walk(root,followlinks=False):
     dirs[:]=[d for d in dirs if not d.startswith('.') and not pathlib.Path(directory,d).is_symlink()]
     for name in names:
      p=pathlib.Path(directory,name);count+=1;assert count<=MAX_FILES,'Filesystem inventory limit reached'
      if p.suffix.lower() not in EXT or p.is_symlink():continue
      relative=str(p.relative_to(ROOT))
      if relative in seen or relative in protected:continue
      seen.add(relative);st=p.lstat()
      if not stat.S_ISREG(st.st_mode):continue
      fp=identity(st);key=hashlib.sha256(relative.encode()).hexdigest();old=previous.get(key);first=old['first_seen'] if old and old.get('identity')==fp else now
      current[key]={'identity':fp,'first_seen':first};report['candidates']+=1
      if eligible(old,fp,now,scanned) and (st.st_dev,st.st_ino) not in opened:todo.append((p,fp,key))
   report['eligible_files']=len(todo)
   assert time.time()-v['observed_at']<120,'Inventory expired during evaluation'
   for p,fp,key in todo:
    if report['removed_files']>=MAX_REMOVE or report['removed_bytes']+fp[2]>MAX_BYTES:break
    if active_workers():break
    if str(p.relative_to(ROOT)) in managed_paths():continue
    if time.time()-v['observed_at']>=120:break
    if p.resolve()!=p:continue
    fd=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
     st=os.stat(p.name,dir_fd=fd,follow_symlinks=False)
     if identity(st)!=fp or (st.st_dev,st.st_ino) in open_files():continue
     os.unlink(p.name,dir_fd=fd);os.fsync(fd)
    finally:os.close(fd)
    with (STATE/'audit.jsonl').open('a') as a:a.write(json.dumps({'at':time.time(),'file_id':key,'bytes':fp[2],'action':'removed_confirmed_unindexed_orphan'})+'\n')
    report['removed_files']+=1;report['removed_bytes']+=fp[2];current.pop(key,None)
   tmp=STATE/'candidates.tmp';tmp.write_text(json.dumps(current));tmp.chmod(0o600);os.replace(tmp,prev_path)
   checkpoint.write_text(json.dumps({'count':len(v['indexed']),'at':time.time()}));checkpoint.chmod(0o600)
   report['storage']=[]
   for dev,x in volumes.items():
    fs=os.statvfs(x['path']);after=fs.f_bavail*fs.f_frsize;report['storage'].append({'volume_id':hashlib.sha256(str(dev).encode()).hexdigest()[:12],'free_before_bytes':x['before'],'free_after_bytes':after,'change_bytes':after-x['before']})
   report['freed_bytes']=sum(max(0,x['change_bytes']) for x in report['storage']);report['state']='healthy';report['reason']='Cleanup completed; remaining candidates await stability and completed scan checks.' if current else 'No confirmed orphans remain.'
   if report['removed_bytes'] and report['freed_bytes']<report['removed_bytes']:report['space_note']='Physical free space can lag deletion or remain retained by snapshots, shared blocks or concurrent writes. No snapshots were removed.'
  except Exception as exc:
   report['state']='held';report['reason']=str(exc) if isinstance(exc,AssertionError) else 'Required cleanup evidence unavailable ('+type(exc).__name__+').'
  report['finished_at']=time.time();tmp=STATE/'current.tmp';tmp.write_text(json.dumps(report));tmp.chmod(0o600);os.replace(tmp,STATE/'current.json');print(json.dumps(report))
if __name__=='__main__':main()
