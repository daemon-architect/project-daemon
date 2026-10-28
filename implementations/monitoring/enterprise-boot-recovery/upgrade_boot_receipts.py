#!/usr/bin/python3
"""Replace only the reviewed native worker; retain policy, guards and retry history."""
import pathlib,json,sys,subprocess,time,hashlib
v=json.load(sys.stdin);p=pathlib.Path('/usr/local/sbin/daemon-media-boot-recovery');assert hashlib.sha256(p.read_bytes()).hexdigest()=='69395c33fb0df6b2b4d236e4f2c76decb48ef45c0b297d48a03a25b4bd97d4ff'
compile(v['source'],str(p),'exec')
def run(a,timeout=30):return subprocess.check_output(a,text=True,stderr=subprocess.PIPE,timeout=timeout).strip()
assert run(['systemctl','is-active','daemon-media-boot-recovery.timer'])=='active';subprocess.run(['systemctl','stop','daemon-media-boot-recovery.timer'],capture_output=True,check=True,timeout=20)
end=time.monotonic()+30
while run(['systemctl','show','daemon-media-boot-recovery.service','-p','ActiveState','--value']) in ['active','activating','deactivating']:
 if time.monotonic()>end:
  subprocess.run(['systemctl','start','daemon-media-boot-recovery.timer'],capture_output=True,check=True,timeout=20);raise RuntimeError('Current worker still active; original timer restored')
 time.sleep(1)
cp=pathlib.Path('/var/backups/daemon')/('completed-boot-receipts-'+str(time.time_ns()));cp.mkdir(parents=True,mode=0o700);(cp/'worker').write_bytes(p.read_bytes());(cp/'worker').chmod(0o600);q=p.with_suffix('.new');q.write_text(v['source']);q.chmod(p.stat().st_mode&0o777);q.replace(p)
# No policy, key, mount, state, guard or guest change is requested here.
subprocess.run(['systemctl','start','daemon-media-boot-recovery.timer'],capture_output=True,check=True,timeout=20);subprocess.run(['systemctl','start','daemon-media-boot-recovery.service'],capture_output=True,check=True,timeout=120);receipt=json.loads(pathlib.Path('/var/lib/daemon/enterprise-boot-recovery/current.json').read_text());assert receipt['state']=='healthy' and len(receipt['checks'])==11 and receipt['start_attempt_count']==0
print(json.dumps({'deployed':True,'checkpoint':str(cp),'worker_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'completed_decisions':len(receipt['checks']),'current_start_attempts':receipt['start_attempt_count'],'policy_and_history_preserved':True}))
