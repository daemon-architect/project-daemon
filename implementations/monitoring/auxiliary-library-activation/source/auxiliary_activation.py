#!/usr/bin/python3
"""Activate replaced libraries in a fixed set of auxiliary services; never reboot."""
import datetime,fcntl,hashlib,json,os,pathlib,re,subprocess,time
BASE=pathlib.Path('/var/lib/daemon/library-activation')
CONFIG=pathlib.Path('/etc/daemon/library-activation.json')
UNITS=('rngd.service','clamav-freshclam.service','fwupd.service')
PROTECTED=('plexmediaserver.service','seerr.service','radarr.service','sonarr.service','prowlarr.service','daemon-sabnzbd.service','sshd.service','NetworkManager.service')
LIMIT=3
COOLDOWN=900

def run(args,timeout=15):return subprocess.run(args,capture_output=True,text=True,timeout=timeout)
def properties(unit):
 p=run(['/usr/bin/systemctl','show',unit,'-p','LoadState','-p','ActiveState','-p','MainPID','-p','BindsTo','-p','PartOf','-p','PropagatesStopTo'])
 if p.returncode:raise RuntimeError('unit_inspection_failed')
 return dict(x.split('=',1) for x in p.stdout.splitlines() if '=' in x)
def snapshot():
 result={}
 for n in PROTECTED:
  row=properties(n)
  if row.get('LoadState')=='loaded':result[n]={'active':row.get('ActiveState'),'pid':row.get('MainPID')}
 return result

def replaced_maps(pid):
 if type(pid) is not int or pid<=0:raise ValueError('invalid_pid')
 p=pathlib.Path('/proc')/str(pid);maps=(p/'maps').read_text();exe=os.readlink(p/'exe')
 return any(x.endswith(' (deleted)') and any(t in x for t in ['/usr/lib/','/usr/lib64/','/lib/','/lib64/','/usr/bin/','/usr/sbin/']) for x in maps.splitlines()) or exe.endswith(' (deleted)')
def eligible(row,affected):
 return row.get('LoadState')=='loaded' and row.get('ActiveState')=='active' and int(row.get('MainPID','0'))>0 and affected and not row.get('PartOf') and not row.get('PropagatesStopTo') and not row.get('BindsTo')
def budget(history,unit,now):
 today=datetime.datetime.fromtimestamp(now,datetime.timezone.utc).date().isoformat();row=history.get(unit,{})
 if row.get('day')!=today:row={'day':today,'attempts':0,'last_at':0}
 return row, row['attempts']<LIMIT and now-row['last_at']>=COOLDOWN

def save(name,value):
 p=BASE/name;tmp=p.with_suffix('.pending');tmp.write_text(json.dumps(value,indent=2));tmp.chmod(0o600);tmp.replace(p)
def maintenance_busy():
 for p in pathlib.Path('/proc').iterdir():
  if not p.name.isdigit():continue
  try:
   if (p/'comm').read_text().strip() in ['dnf','dnf5','rpm','fwupdmgr','fwupdtool']:return True
  except FileNotFoundError:continue
 return False

def main():
 os.umask(0o077);assert os.geteuid()==0;st=CONFIG.stat();assert st.st_uid==0 and st.st_mode&0o077==0 and not CONFIG.is_symlink()
 cfg=json.loads(CONFIG.read_text());machine=pathlib.Path('/etc/machine-id').read_text().strip();assert cfg=={'schema':1,'machine_id_sha256':hashlib.sha256(machine.encode()).hexdigest()}
 BASE.mkdir(mode=0o700,parents=True,exist_ok=True);lock=(BASE/'lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 now=time.time();out={'observed_at':now,'state':'checking','changed':[],'deferred':[],'errors':[],'policy':'Three fixed auxiliary units only; no network/application restart or reboot'}
 history=json.loads((BASE/'attempts.json').read_text()) if (BASE/'attempts.json').exists() else {};before=snapshot()
 if maintenance_busy():out.update(state='deferred',reason='package_or_firmware_client_active');save('current.json',out);print(json.dumps(out));return
 for unit in UNITS:
  row=properties(unit)
  if row.get('LoadState')!='loaded' or row.get('ActiveState')!='active':continue
  try:
   old=int(row['MainPID']);affected=replaced_maps(old)
   if not affected:continue
   if not eligible(row,affected):out['deferred'].append({'unit':unit,'reason':'dependency_scope'});continue
   allowance,allowed=budget(history,unit,time.time())
   if not allowed:out['deferred'].append({'unit':unit,'reason':'attempt_or_cooldown_limit'});continue
   if maintenance_busy():out['deferred'].append({'unit':unit,'reason':'package_or_firmware_client_active'});break
   assert snapshot()==before,'protected_process_changed'
   allowance['attempts']+=1;allowance['last_at']=time.time();history[unit]=allowance;save('attempts.json',history)
   p=run(['/usr/bin/systemctl','restart',unit],35)
   good=False
   for _ in range(20):
    after=properties(unit);pid=int(after.get('MainPID','0'))
    if after.get('ActiveState')=='active' and pid>0 and pid!=old and not replaced_maps(pid):good=True;break
    time.sleep(.25)
   assert p.returncode==0 and good,'activation_acceptance_failed'
   assert snapshot()==before,'protected_process_changed'
   out['changed'].append({'unit':unit,'active':True,'replaced_mapping':False});save('current.json',out)
  except Exception as e:out['errors'].append({'unit':unit,'category':str(e) if isinstance(e,AssertionError) else type(e).__name__});break
 out.update(observed_at=time.time(),state='failed' if out['errors'] else 'attention' if out['deferred'] else 'healthy',protected_processes_unchanged=snapshot()==before)
 save('current.json',out);print(json.dumps(out))
 if out['errors']:raise SystemExit(1)
if __name__=='__main__':main()
