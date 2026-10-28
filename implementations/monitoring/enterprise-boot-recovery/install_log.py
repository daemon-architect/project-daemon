#!/usr/bin/python3
# Root entry point extracted from the reviewed deployment orchestration.
import pathlib,json,sys,subprocess,time,hashlib
v=json.load(sys.stdin);p=pathlib.Path('/usr/local/sbin/daemon-log-sync');s=p.read_text();assert 'ARCHIVE_SOURCE_VERIFIED' not in s;assert 'rsync -a "$SOURCE" "$DEST"' in s and 'EXPECTED=' in s
assert '--delete' not in s and '--remove-source-files' not in s
cp=pathlib.Path('/var/backups/daemon')/('log-sync-recovery-'+str(time.time_ns()));cp.mkdir(mode=0o700,parents=True);(cp/'script').write_text(s);(cp/'script').chmod(0o600)
fragment=v['fragment'];anchor='flock -n 9 || exit 0';assert s.count(anchor)==1;new=s.replace(anchor,anchor+'\n'+fragment);anchor='rsync -a "$SOURCE" "$DEST"';new=new.replace(anchor,'ARCHIVE_SOURCE_VERIFIED=1\nARCHIVE_STEP=copying\narchive_receipt copying 0\n'+anchor+'\nARCHIVE_STEP=completed');q=p.with_name(p.name+'.new');q.write_text(new);q.chmod(p.stat().st_mode&0o777);subprocess.run(['bash','-n',str(q)],capture_output=True,check=True,timeout=15);q.replace(p)
drop=pathlib.Path('/etc/systemd/system/daemon-log-sync.timer.d/90-reliable-calendar.conf');assert not drop.exists();drop.parent.mkdir(parents=True,exist_ok=True);drop.write_text(v['override']);drop.chmod(0o644)
subprocess.run(['systemd-analyze','verify','daemon-log-sync.timer'],capture_output=True,check=True,timeout=20);subprocess.run(['systemctl','daemon-reload'],capture_output=True,check=True,timeout=20);subprocess.run(['systemctl','restart','daemon-log-sync.timer'],capture_output=True,check=True,timeout=20)
fields=subprocess.check_output(['systemctl','show','daemon-log-sync.timer','-p','ActiveState','-p','NextElapseUSecRealtime'],text=True);props=dict(x.split('=',1) for x in fields.splitlines() if '=' in x);assert props['ActiveState']=='active' and props['NextElapseUSecRealtime']
state=subprocess.check_output(['systemctl','show','daemon-log-sync.service','-p','ActiveState','--value'],text=True).strip()
# One bounded copy validates the first receipt if no earlier archival job is active.
started=False
if state not in ['active','activating','deactivating']:
 subprocess.run(['systemctl','start','--no-block','daemon-log-sync.service'],capture_output=True,check=True,timeout=20);started=True
print(json.dumps({'deployed':True,'checkpoint':str(cp),'copy_started_for_first_receipt':started,'existing_active_copy_interrupted':False,'future_deadline':props['NextElapseUSecRealtime'],'source_sha256':hashlib.sha256(new.encode()).hexdigest()}))
