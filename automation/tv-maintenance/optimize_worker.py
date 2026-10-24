raise RuntimeError('TV optimization suspended after reported lockup; diagnose before reapplying')
import json, pathlib, re, subprocess, sys, time
v=json.load(sys.stdin)
target=v['ip']+':5555'
root=pathlib.Path('/var/lib/daemon/bravia-maintenance')
root.mkdir(mode=0o700,parents=True,exist_ok=True)
checkpoint=root/('optimization-'+str(time.time_ns()))
checkpoint.mkdir(mode=0o700)
packages=['com.espn.score_center','com.hulu.livingroomplus','com.disney.disneyplus','com.netflix.ninja','com.amazon.amazonvideo.livingroom','com.amazon.aiv.us','air.com.vudu.air.DownloaderTablet','com.crackle.androidtv','com.google.android.videos','com.google.android.music','tv.samba.ssm','com.sony.dtv.sonyselect']
keys=['window_animation_scale','transition_animation_scale','animator_duration_scale']
protected=['com.spotify.tv.android','com.plexapp.android','com.google.android.youtube.tv','com.google.android.tvlauncher','com.google.android.tvrecommendations','com.google.android.apps.mediashell','com.google.android.gms','com.android.vending','com.android.bluetooth','com.sony.dtv.braviasyncservice','com.sony.dtv.tvinput.external','com.sony.dtv.tvinput.tuner','com.google.android.tv.remote.service','com.sony.dtv.braviabluetoothservice','com.google.android.inputmethod.latin']
def a(*args,timeout=30):
 p=subprocess.run(['adb','-s',target,'shell',*args],capture_output=True,text=True,timeout=timeout)
 return p.returncode,p.stdout,p.stderr
def state(pkg):
 s=a('dumpsys','package',pkg)[1]
 m=re.search(r'User 0:[^\n]*enabled=(\d+)',s)
 assert m,'Package state unavailable'
 return int(m.group(1))
def save(name,data):
 p=checkpoint/name;p.write_text(json.dumps(data,indent=2));p.chmod(0o600)
def measure():
 o={};s=a('cat','/proc/meminfo')[1]
 o['memory_kib']={k:int(n) for k,n in re.findall(r'^(MemTotal|MemFree|Cached|SwapTotal|SwapFree):\s+(\d+)',s,re.M)}
 ps=a('ps','-A','-o','PID,RSS,NAME')[1].splitlines()[1:]
 o['target_processes']=[{'package':l.split()[2],'rss_kib':int(l.split()[1])} for l in ps if len(l.split())==3 and any(l.split()[2]==p or l.split()[2].startswith(p+':') for p in packages)]
 def cpu():return [int(x) for x in a('cat','/proc/stat')[1].splitlines()[0].split()[1:9]]
 b=cpu();time.sleep(2);c=cpu();d=[y-x for x,y in zip(b,c)];o['cpu_busy_percent']=round(100*(sum(d)-d[3]-d[4])/sum(d),2) if sum(d)>0 else None
 return o
assert subprocess.run(['adb','-s',target,'get-state'],capture_output=True,text=True).stdout.strip()=='device'
assert not re.search(r'state=3(?:,|\s)',a('dumpsys','media_session')[1]),'Playback active; tuning deferred'
original={'packages':{p:state(p) for p in packages},'settings':{k:a('settings','get','global',k)[1].strip() for k in keys},'protected':{p:state(p) for p in protected}}
save('original-state.json',original)
rollback=['#!/system/bin/sh']
for p,s in original['packages'].items():rollback.append('pm '+{0:'default-state',1:'enable',2:'disable',3:'disable-user',4:'disable-until-used'}[s]+' --user 0 '+p)
for k,s in original['settings'].items():
 assert s=='null' or re.fullmatch(r'[0-9.]+',s)
 rollback.append('settings '+('delete global '+k if s=='null' else 'put global '+k+' '+s))
p=checkpoint/'rollback.sh';p.write_text('\n'.join(rollback)+'\n');p.chmod(0o600)
out={'checkpoint':str(checkpoint),'before':measure(),'changes':[]}
changed=[]
try:
 for pkg in packages:
  rc,stdout,stderr=a('pm','disable-user','--user','0',pkg)
  assert rc==0 and state(pkg)==3,'Disable verification failed'
  changed.append(pkg);out['changes'].append(pkg)
 for key in keys:
  assert a('settings','put','global',key,'0.5')[0]==0
  assert a('settings','get','global',key)[1].strip()=='0.5'
 assert {p:state(p) for p in protected}==original['protected'],'Protected package state changed'
 time.sleep(5)
 out['after']=measure();out['protected_states_unchanged']=True
 out['animations']={k:a('settings','get','global',k)[1].strip() for k in keys}
 out['launch_checks']={}
 for pkg in ['com.plexapp.android','com.google.android.youtube.tv']:
  resolved=a('cmd','package','resolve-activity','--brief','-a','android.intent.action.MAIN','-c','android.intent.category.LEANBACK_LAUNCHER',pkg)[1].splitlines()[-1]
  assert resolved.startswith(pkg+'/')
  rc,s,e=a('am','start','-W','-n',resolved,timeout=45)
  out['launch_checks'][pkg]={'exit':rc,'status_ok':'Status: ok' in s,'total_time_ms':next((int(x) for x in re.findall(r'TotalTime:\s*(\d+)',s)),None)}
  assert rc==0 and 'Status: ok' in s,'App launch check failed'
 a('input','keyevent','KEYCODE_HOME');out['home_resolves']='com.google.android.tvlauncher/' in a('cmd','package','resolve-activity','--brief','-a','android.intent.action.MAIN','-c','android.intent.category.HOME')[1]
 assert out['home_resolves'],'Home resolution failed'
 out['success']=True
except Exception as e:
 out['success']=False;out['error_type']=type(e).__name__
 for pkg in changed:a('pm',{0:'default-state',1:'enable',2:'disable',3:'disable-user',4:'disable-until-used'}[original['packages'][pkg]],'--user','0',pkg)
 for k,s in original['settings'].items():a('settings','delete','global',k) if s=='null' else a('settings','put','global',k,s)
 out['rollback_verified']=all(state(p)==s for p,s in original['packages'].items()) and all(a('settings','get','global',k)[1].strip()==s for k,s in original['settings'].items())
save('result.json',out)
print(json.dumps(out))
