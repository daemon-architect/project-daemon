"""Install reviewed distribution fixes without application restart or reboot."""
import pathlib,subprocess,json,time,os
root=pathlib.Path('/var/lib/daemon/vulnerability-remediation');root.mkdir(parents=True,exist_ok=True,mode=0o700);run=root/str(int(time.time()));run.mkdir(mode=0o700)
packages=['kbd','kbd-legacy','kbd-misc','kernel-core','kernel-modules','kernel-modules-core','kernel-modules-extra','kernel-tools','kernel-tools-libs','libssh','libssh-config','python3-idna','python3-urllib3']
state={'state':'patching','started_at':time.time(),'requested_packages':packages,'excluded':'rpcbind deferred to avoid live storage disruption; Plex application unchanged','running_kernel':subprocess.check_output(['uname','-r'],text=True).strip()}
def save():(root/'current.json').write_text(json.dumps(state))
def versions():
 p=subprocess.run(['rpm','-q','--qf','%{NAME} %{VERSION}-%{RELEASE}.%{ARCH}\n',*packages],capture_output=True,text=True);return [l for l in p.stdout.splitlines() if len(l.split())==2]
save();before=versions()
try:
 with (run/'dnf.log').open('w') as log:
  p=subprocess.run(['dnf','-y','--setopt=gpgcheck=1','--setopt=sslverify=1','--setopt=keepcache=1','--setopt=installonly_limit=0','upgrade',*packages],stdout=log,stderr=subprocess.STDOUT,timeout=900)
 assert p.returncode==0,'Distribution update failed'
 after=versions();state.update(state='installed',completed_at=time.time(),packages_before=before,packages_after=after,running_kernel_after=subprocess.check_output(['uname','-r'],text=True).strip(),reboot_performed=False,application_restart_requested=False)
except Exception as e:state.update(state='failed',error=type(e).__name__)
save();print(json.dumps({'state':state['state'],'reboot_performed':False}))
