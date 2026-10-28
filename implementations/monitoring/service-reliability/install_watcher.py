#!/usr/bin/python3
"""Narrow existing watcher upgrade; never restarts Plex or changes media."""
import pathlib,json,sys,subprocess,time,hashlib,os
v=json.load(sys.stdin);p=pathlib.Path('/usr/local/sbin/daemon-plex-media-watch');assert hashlib.sha256(p.read_bytes()).hexdigest()=='32f3664e5ae04291d4688427376997f82545bc9f8b5a6caab43a6d133c571336'
module=pathlib.Path('/usr/local/lib/daemon/watch_state.py');assert not module.exists(),'Inspect existing module before replacing';drop=pathlib.Path('/etc/systemd/system/daemon-plex-media-watch.timer.d/90-reliable-calendar.conf');assert not drop.exists()
def run(args,timeout=20):return subprocess.check_output(args,text=True,stderr=subprocess.PIPE,timeout=timeout).strip()
pid=run(['systemctl','show','plexmediaserver.service','-p','MainPID','--value']);assert int(pid)>0 and run(['systemctl','is-active','plexmediaserver.service'])=='active'
subprocess.run(['systemctl','stop','daemon-plex-media-watch.timer'],capture_output=True,check=True,timeout=20);end=time.monotonic()+100
while run(['systemctl','show','daemon-plex-media-watch.service','-p','ActiveState','--value']) in ['active','activating','deactivating']:
 if time.monotonic()>end:subprocess.run(['systemctl','start','daemon-plex-media-watch.timer'],capture_output=True,check=True);raise RuntimeError('Watcher active; original timer restored')
 time.sleep(1)
cp=pathlib.Path('/var/backups/daemon')/('plex-watch-state-'+str(time.time_ns()));cp.mkdir(parents=True,mode=0o700);(cp/'worker').write_bytes(p.read_bytes());(cp/'worker').chmod(0o600);state=pathlib.Path('/var/lib/daemon/plex-media-watch/current.json')
if state.exists():(cp/'current.json').write_bytes(state.read_bytes());(cp/'current.json').chmod(0o600)
compile(v['worker'],str(p),'exec');compile(v['module'],str(module),'exec')
for dest,body,mode in [(p,v['worker'],p.stat().st_mode&0o777),(module,v['module'],0o750),(drop,v['calendar'],0o644)]:
 dest.parent.mkdir(parents=True,exist_ok=True);q=dest.with_name(dest.name+'.new');q.write_text(body);q.chmod(mode);q.replace(dest)
subprocess.run(['systemd-analyze','verify','daemon-plex-media-watch.service','daemon-plex-media-watch.timer'],capture_output=True,check=True,timeout=20);subprocess.run(['systemctl','daemon-reload'],capture_output=True,check=True,timeout=20);subprocess.run(['systemctl','start','daemon-plex-media-watch.timer'],capture_output=True,check=True,timeout=20);subprocess.run(['systemctl','start','daemon-plex-media-watch.service'],capture_output=True,check=True,timeout=100)
r=json.loads(state.read_text());assert r['state']=='healthy';assert run(['systemctl','show','plexmediaserver.service','-p','MainPID','--value'])==pid
print(json.dumps({'deployed':True,'checkpoint':str(cp),'plex_process_unchanged':True,'state':r['state'],'library_count':len(r['libraries']),'pending_libraries':sum(bool(x['pending']) for x in r['libraries'].values()),'scans_requested':r['scans_requested'],'state_recovery':r.get('last_state_recovery'),'worker_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'module_sha256':hashlib.sha256(module.read_bytes()).hexdigest(),'native_timer_rearmed':True}))
