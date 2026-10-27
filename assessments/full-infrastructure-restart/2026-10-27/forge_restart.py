#!/usr/bin/python3
"""One-shot graceful host restart and persistent boot acceptance, with no network changes."""
import json,pathlib,subprocess,sys,time,os
B=pathlib.Path('/var/lib/daemon/environment-restart-20261027')
EXPECTED={100,501,521,522,523,525,529,531,532,540,541}
def run(args,timeout=60):
 p=subprocess.run(args,capture_output=True,text=True,timeout=timeout)
 if p.returncode:raise RuntimeError('Command failed: '+args[0])
 return p.stdout.strip()
def guests():return json.loads(run(['pvesh','get','/cluster/resources','--type','vm','--output-format','json']))
def save(state,**kw):
 p=B/'host-status.tmp';p.write_text(json.dumps({'state':state,'observed_at':time.time(),**kw},indent=2));p.chmod(0o600);p.replace(B/'host-status.json')
def boot():return pathlib.Path('/proc/sys/kernel/random/boot_id').read_text().strip()
def verify():
 d=json.loads((B/'host-plan.json').read_text())
 if boot()==d['boot_id']:return
 deadline=time.monotonic()+900
 while time.monotonic()<deadline:
  try:
   rows=guests();running={x['vmid'] for x in rows if x.get('status')=='running'}
   mounts={}
   for p in ['/mnt/daemon-plex-media','/mnt/daemon-media-import','/mnt/daemon-media-staging']:
    r=subprocess.run(['findmnt','-rn','-M',p,'-t','cifs,ext4','-o','FSTYPE'],capture_output=True,text=True,timeout=10);mounts[p]=bool(r.returncode==0 and r.stdout.strip())
   good=running==EXPECTED and all(mounts.values())
   save('BOOT_INFRASTRUCTURE_PASS' if good else 'WAITING_FOR_BOOT_READINESS',boot_changed=True,expected_guests_running=sorted(running&EXPECTED),unexpected_guests=sorted(running-EXPECTED),missing_guests=sorted(EXPECTED-running),required_mounts_ready=all(mounts.values()),application_checks='Pending independent service acceptance; running VM is not application health.')
   if good:
    (B/'boot-verified').touch(mode=0o600);return
  except Exception:pass
  time.sleep(15)
 save('BOOT_VERIFICATION_DEADLINE_EXCEEDED',boot_changed=True)
 raise SystemExit(1)
def restore_schedules():
 p=B/'schedules.json';units=json.loads(p.read_text()) if p.exists() else []
 if units:run(['systemctl','start',*units])
 d=json.loads((B/'host-plan.json').read_text())
 code="import pathlib,json,subprocess;p=pathlib.Path('/var/lib/daemon/environment-restart-20261027/schedules.json');u=json.loads(p.read_text()) if p.exists() else [];subprocess.run(['systemctl','start',*u],check=True,capture_output=True,timeout=60) if u else None;print(json.dumps({'restored':len(u)}))"
 import shlex
 command=['ssh','-F','/dev/null','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=6','-i','/var/lib/daemon/ctrl-management/id_ed25519','root@'+d['controller'],'python3 -c '+shlex.quote(code)]
 for attempt in range(12):
  try:run(command,timeout=75);return
  except Exception:
   if attempt==11:raise
   time.sleep(5)

def restart():
 d=json.loads((B/'host-plan.json').read_text());assert boot()==d['boot_id']
 assert {x['vmid'] for x in guests() if x.get('status')=='running'}==EXPECTED
 assert json.loads(run(['pvesh','get','/nodes/forge-01/tasks','--source','active','--output-format','json']))==[]
 stopped=[]
 media_recovery_active=run(['systemctl','show','daemon-media-boot-recovery.timer','-p','ActiveState','--value'])=='active'
 try:
  run(['systemctl','stop','pvescheduler','daemon-media-boot-recovery.timer'])
  assert json.loads(run(['pvesh','get','/nodes/forge-01/tasks','--source','active','--output-format','json']))==[]
  save('GRACEFUL_GUEST_SHUTDOWN',stopped=stopped)
  for vm in [541,532,531,529,100,525,522,521,501,523,540]:
   run(['qm','shutdown',str(vm),'--timeout','240','--forceStop','0'],260)
   assert run(['qm','status',str(vm)])=='status: stopped'
   stopped.append(vm);save('GRACEFUL_GUEST_SHUTDOWN',stopped=stopped)
  save('HOST_REBOOT_REQUESTED',stopped=stopped)
  run(['systemctl','reboot'])
 except Exception as e:
  failed=[]
  for vm in [501,523,521,522,525,100,529,531,532,540,541]:
   try:
    if run(['qm','status',str(vm)])=='status: stopped':run(['qm','start',str(vm)],150)
   except Exception:failed.append(vm)
  run(['systemctl','start','pvescheduler'])
  schedules_restored=False
  try:
   if media_recovery_active:run(['systemctl','start','daemon-media-boot-recovery.timer'])
   restore_schedules();schedules_restored=True
  except Exception:pass
  save('RESTART_ABORTED',reason=type(e).__name__,restore_failed=failed,schedules_restored=schedules_restored)
  raise SystemExit(1)
if __name__=='__main__':
 os.umask(0o077);B.mkdir(parents=True,exist_ok=True)
 if sys.argv[1]=='verify':verify()
 elif sys.argv[1]=='restart':restart()
 else:raise SystemExit('Expected verify or restart')
