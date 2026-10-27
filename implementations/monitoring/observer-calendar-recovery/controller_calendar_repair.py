import pathlib,json,sys,subprocess,time,datetime,shutil,urllib.request,re
v=json.load(sys.stdin);ACTION=v['action'];CONF='90-reliable-calendar.conf'
CADENCE={'daemon-argus-correlator':60,'daemon-argus-detection-bridge':30,'daemon-coverage-freshness':60,'daemon-plex-usage':30,'daemon-security-attention':60,'daemon-security-confidence':60,'daemon-security-corroboration':60,'daemon-security-response-proposals':30,'daemon-service-directory':180,'phoenix-transaction-observer':60,'phoenix-watchdog':60}
STATE=pathlib.Path('/opt/daemon/state/phoenix/observer-calendar-recovery-current.json')
def cmd(*a):
 p=subprocess.run(a,capture_output=True,text=True,timeout=30)
 if p.returncode:raise RuntimeError('Native command failed')
 return p.stdout

def body(seconds):
 spec={30:'*-*-* *:*:00,30',60:'*-*-* *:*:00',180:'*-*-* *:0/3:00'}[seconds]
 return '[Timer]\nOnBootSec=\nOnStartupSec=\nOnActiveSec=\nOnUnitActiveSec=\nOnUnitInactiveSec=\nOnCalendar=\nOnCalendar='+spec+'\nAccuracySec=1s\nPersistent=true\n'

def properties(name):
 text=cmd('systemctl','show',name,'--property=LoadState,ActiveState,SubState,UnitFileState,Unit,LastTriggerUSec,NextElapseUSecRealtime,TimersCalendar')
 return dict(x.split('=',1) for x in text.splitlines() if '=' in x)

def inspect():
 out={name:properties(name+'.timer') for name in CADENCE}
 stamp=None;available=None;p=pathlib.Path('/opt/daemon/state/phoenix/coverage-freshness-current.json')
 if p.is_file():
  d=json.loads(p.read_text());stamp=d.get('observed_at');available=d.get('available')
 return {'observed_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'timers':out,'freshness_observed_at':stamp,'freshness_available':available,'api_started':cmd('systemctl','show','phoenix-api.service','--property=ExecMainStartTimestamp','--value').strip()}

def write(value):
 q=STATE.with_suffix('.tmp');q.write_text(json.dumps(value,indent=2));q.chmod(0o644);q.replace(STATE)

if ACTION=='inspect':
 result=inspect();print(json.dumps(result));raise SystemExit(0)
if ACTION=='rollback':
 d=json.loads(STATE.read_text());backup=pathlib.Path(d['checkpoint']);assert backup.parent==pathlib.Path('/var/backups/daemon') and re.fullmatch(r'observer-calendar-[0-9]+',backup.name) and not backup.is_symlink() and backup.is_dir(),'Unexpected checkpoint location'
 st=backup.stat();assert st.st_uid==0 and st.st_mode&0o077==0,'Untrusted checkpoint owner/mode'
 meta_path=backup/'metadata.json';assert not meta_path.is_symlink() and meta_path.is_file() and meta_path.stat().st_uid==0 and meta_path.stat().st_mode&0o022==0,'Untrusted checkpoint metadata'
 meta=json.loads(meta_path.read_text());assert set(meta)==set(CADENCE) and all(x=={'prior_override_present':False} for x in meta.values()),'Unexpected checkpoint unit scope'
 for name in CADENCE:
  p=pathlib.Path('/etc/systemd/system')/(name+'.timer.d')/CONF
  assert p.is_file() and p.read_text()==body(CADENCE[name]),'Unexpected override edit; refuse rollback'
 for name,entry in meta.items():
  p=pathlib.Path('/etc/systemd/system')/(name+'.timer.d')/CONF
  p.unlink()
 cmd('systemctl','daemon-reload');cmd('systemctl','restart',*[name+'.timer' for name in CADENCE]);result={'state':'calendar_overrides_rolled_back','observed_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'checkpoint':str(backup)};write(result);print(json.dumps(result));raise SystemExit(0)
assert ACTION=='apply'
before=inspect()
for name in CADENCE:
 d=before['timers'][name];assert d.get('LoadState')=='loaded' and d.get('UnitFileState')=='enabled','Only existing enabled observers permitted'
 p=pathlib.Path('/etc/systemd/system')/(name+'.timer.d')/CONF
 assert not p.exists(),'Existing override requires explicit reconciliation'
health=pathlib.Path('/usr/local/bin/phoenix-watchdog.sh').read_text();m=re.search(r'^URL="([^"]+)"$',health,re.M);assert m and m[1].startswith('http://127.0.0.1:9400/')
with urllib.request.urlopen(m[1],timeout=5) as response:assert response.status==200,'Watchdog health precondition failed'
sync=subprocess.run(['timedatectl','show','--property=NTPSynchronized','--value'],capture_output=True,text=True,timeout=10)
clock_ok=sync.returncode==0 and sync.stdout.strip()=='yes'
if not clock_ok:
 p=subprocess.run(['chronyc','tracking'],capture_output=True,text=True,timeout=10);clock_ok=p.returncode==0 and bool(re.search(r'Leap status\s*:\s*Normal',p.stdout))
assert clock_ok,'Calendar repair requires synchronized wall clock'
backup=pathlib.Path('/var/backups/daemon')/('observer-calendar-'+str(time.time_ns()));backup.mkdir(mode=0o700);metadata={}
for name in CADENCE:
 base=pathlib.Path('/etc/systemd/system')/(name+'.timer');assert base.is_file();shutil.copy2(base,backup/(name+'.base.timer'));metadata[name]={'prior_override_present':False}
(backup/'metadata.json').write_text(json.dumps(metadata));(backup/'baseline.json').write_text(json.dumps(before))
written=[]
try:
 for name,seconds in CADENCE.items():
  p=pathlib.Path('/etc/systemd/system')/(name+'.timer.d')/CONF;p.parent.mkdir(mode=0o755,exist_ok=True);p.write_text(body(seconds));p.chmod(0o644);written.append(p)
 cmd('systemd-analyze','verify',*[str(pathlib.Path('/etc/systemd/system')/(name+'.timer')) for name in CADENCE]);cmd('systemctl','daemon-reload');cmd('systemctl','restart',*[name+'.timer' for name in CADENCE])
except Exception:
 for p in written:p.unlink(missing_ok=True)
 cmd('systemctl','daemon-reload');raise
result={'state':'calendar_observation_pending','deployed_at_epoch':time.time(),'checkpoint':str(backup),'before':before,'after':inspect(),'cadence_seconds':CADENCE,'clock_synchronized':clock_ok,'scope':'Existing enabled observer timers only. Preserve collector/watchdog policy, rate limits, credentials and randomized jitter. No installation, backup, firewall, VPN, host power or guest configuration change.'};write(result);print(json.dumps(result))
