#!/usr/bin/python3
from pathlib import Path
import fcntl,json,os,subprocess,time
root=Path('/var/lib/daemon/enterprise-updates');root.mkdir(parents=True,exist_ok=True,mode=0o700)
lock=(root/'update.lock').open('w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
stamp=str(time.time_ns());run=root/stamp;run.mkdir(mode=0o700)
state={'started_at':time.time(),'host':subprocess.check_output(['hostname'],text=True).strip(),'phase':'preflight','exclusions':['plexmediaserver','wazuh-agent'],'automatic_reboot':False}
def save():
 p=run/'receipt.json';p.write_text(json.dumps(state,indent=2));p.chmod(0o600);t=root/'latest.json.tmp';t.write_text(json.dumps(state,indent=2));t.chmod(0o600);os.replace(t,root/'latest.json')
save()
try:
 usage=os.statvfs('/');free=usage.f_bavail*usage.f_frsize;assert free>5*1024**3
 before=subprocess.run(['systemctl','--failed','--no-legend'],capture_output=True,text=True).stdout
 state.update(phase='updating',free_bytes_before=free,failed_units_before=before.splitlines());save()
 log=(run/'dnf.log').open('w')
 p=subprocess.run(['dnf','-y','--refresh','upgrade','--security','--exclude=plexmediaserver','--exclude=wazuh-agent'],stdout=log,stderr=subprocess.STDOUT,timeout=2400);log.close();assert p.returncode==0
 after=subprocess.run(['systemctl','--failed','--no-legend'],capture_output=True,text=True).stdout
 unexpected=[line for line in after.splitlines() if line not in before.splitlines()]
 assert not unexpected,'New failed units after update'
 reboot=subprocess.run(['dnf','needs-restarting','-r'],capture_output=True,text=True).returncode!=0
 state.update(phase='complete',finished_at=time.time(),new_failed_units=[],reboot_required=reboot,automatic_reboot=False);save()
except Exception as exc:
 state.update(phase='failed',finished_at=time.time(),error=type(exc).__name__,reason=str(exc)[:500]);save();raise
