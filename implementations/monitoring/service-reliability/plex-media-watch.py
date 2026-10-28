#!/usr/bin/python3
"""Detect stable changes on network media mounts and request native Plex scans."""
import json, pathlib, os, time, subprocess, urllib.request, xml.etree.ElementTree as ET, fcntl
import sys
sys.path.insert(0,'/usr/local/lib/daemon')
from watch_state import load_previous,save_state
STATE=pathlib.Path('/var/lib/daemon/plex-media-watch')
STATE.mkdir(parents=True,exist_ok=True,mode=0o700)
lock=(STATE/'lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
status=STATE/'current.json'
def save(data):
 save_state(status,data)
previous,state_recovery=load_previous(status)
try:
 subprocess.run(['/usr/local/sbin/plex-storage-check'],check=True,capture_output=True,timeout=20)
 prefs=ET.parse('/var/lib/plexmediaserver/Library/Application Support/Plex Media Server/Preferences.xml').getroot()
 token=prefs.get('PlexOnlineToken');assert token,'Plex account token unavailable'
 def request(path):
  r=urllib.request.Request('http://127.0.0.1:32400'+path,headers={'X-Plex-Token':token,'X-Plex-Client-Identifier':'daemon-media-watch'})
  with urllib.request.urlopen(r,timeout=15) as response:return response.read()
 sections=ET.fromstring(request('/library/sections'))
 now=time.time();out={'checked_at':now,'state':'healthy','libraries':{},'scans_requested':0}
 if state_recovery and state_recovery.startswith('invalid_state'):previous['last_state_recovery']={'at':now,'reason':state_recovery}
 if previous.get('last_state_recovery'):out['last_state_recovery']=previous['last_state_recovery']
 for section in sections.findall('Directory'):
  sid=section.get('key');assert sid and sid.isdigit()
  paths=[pathlib.Path(n.get('path')) for n in section.findall('Location')]
  paths=[p for p in paths if p.is_relative_to('/srv/plex/media')]
  if not paths:continue
  manifest={}
  for base in paths:
   assert base.is_dir(),'Library path unavailable'
   for directory,dirs,files in os.walk(base,followlinks=False):
    dirs[:]=sorted(n for n in dirs if not n.startswith('.') and not pathlib.Path(directory,n).is_symlink())
    for name in dirs+sorted(files):
     if name.startswith('.'):continue
     p=pathlib.Path(directory,name)
     if p.is_symlink():continue
     s=p.stat();manifest[str(p)]=[s.st_size if p.is_file() else 0,s.st_mtime_ns]
     assert len(manifest)<250000,'Library manifest limit reached'
  old=previous.get('libraries',{}).get(sid,{})
  same=old.get('observed')==manifest
  since=old.get('stable_since',now) if same else now
  applied=old.get('applied')
  record={'name':section.get('title'),'observed':manifest,'stable_since':since,'applied':applied,'last_scan_at':old.get('last_scan_at'),'pending':applied!=manifest}
  if record['pending'] and same and now-since>=55:
   request('/library/sections/'+sid+'/refresh')
   record.update(applied=manifest,last_scan_at=now,pending=False)
   out['scans_requested']+=1
  out['libraries'][sid]=record
 save(out)
 if out['scans_requested']:
  subprocess.run(['logger','-t','plex-media-watch','Detected stable media changes; requested native Plex scans for '+str(out['scans_requested'])+' libraries.'],check=True)
 print(json.dumps({'state':'healthy','scans_requested':out['scans_requested'],'pending_libraries':sum(r['pending'] for r in out['libraries'].values())}))
except Exception as e:
 # Preserve last good manifests so transient failures cannot acknowledge unscanned changes.
 old=dict(previous)
 old.update(state='failed',checked_at=time.time(),error_type=type(e).__name__);save(old)
 subprocess.run(['logger','-p','daemon.err','-t','plex-media-watch','Automatic media indexing check failed: '+type(e).__name__])
 raise SystemExit(1)
