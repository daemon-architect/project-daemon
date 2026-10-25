#!/usr/bin/python3
# Run as root on the specified target; no remote administration helper required.
import argparse,pathlib,os
assert os.geteuid()==0,'Run as root'
parser=argparse.ArgumentParser()
parser.add_argument('--known-hosts-file',required=True);args=parser.parse_args();root=pathlib.Path(__file__).resolve().parent
import json,sys,pathlib,subprocess,os
v={'known':pathlib.Path(args.known_hosts_file).read_text().splitlines(),'controller':(root/'controller.py').read_text()};os.umask(0o077);p=pathlib.Path('/opt/daemon/secrets/hypervisor-updates');(p/'known_hosts').write_text('\n'.join(v['known'])+'\n')
p=pathlib.Path('/etc/daemon');p.mkdir(exist_ok=True);(p/'hypervisor-update-targets.json').write_text(json.dumps({'targets':[{'id':'forge02','name':'forge-02','address':'192.168.80.14'},{'id':'forge01','name':'forge-01','address':'192.168.80.10'}]}))
p=pathlib.Path('/usr/local/sbin/daemon-hypervisor-updates');compile(v['controller'],str(p),'exec');p.write_text(v['controller']);p.chmod(0o700)
u=pathlib.Path('/etc/systemd/system');(u/'daemon-hypervisor-updates.service').write_text('[Unit]\nDescription=Guarded serialized Proxmox package updates\nAfter=network-online.target\n[Service]\nType=oneshot\nExecStart=/usr/local/sbin/daemon-hypervisor-updates\nTimeoutStartSec=2h\nUMask=0077\n')
(u/'daemon-hypervisor-updates.timer').write_text('[Unit]\nDescription=Weekly guarded hypervisor updates\n[Timer]\nOnCalendar=Sat *-*-* 05:30:00 America/New_York\nRandomizedDelaySec=900\nPersistent=true\n[Install]\nWantedBy=timers.target\n')
(u/'daemon-hypervisor-update-observer.service').write_text('[Unit]\nDescription=Observe hypervisor update results and kernel activation\nAfter=network-online.target\n[Service]\nType=oneshot\nExecStart=/usr/local/sbin/daemon-hypervisor-updates observe\nTimeoutStartSec=150\nUMask=0077\n')
(u/'daemon-hypervisor-update-observer.timer').write_text('[Unit]\nDescription=Observe hypervisor updates every five minutes\n[Timer]\nOnBootSec=1min\nOnUnitActiveSec=5min\n[Install]\nWantedBy=timers.target\n')
subprocess.run(['systemctl','daemon-reload'],check=True,capture_output=True);subprocess.run(['systemctl','enable','--now','daemon-hypervisor-update-observer.timer'],check=True,capture_output=True);subprocess.run(['systemctl','start','daemon-hypervisor-update-observer.service'],check=True,capture_output=True,timeout=140)
d=json.loads(pathlib.Path('/opt/daemon/state/phoenix/hypervisor-updates-current.json').read_text());assert len(d['hosts'])==2 and all(h['available'] for h in d['hosts']);print(json.dumps({'observer_available':True,'update_timer_enabled':False,'hosts':[{'name':h['name'],'platform_version':h['platform_version'],'kernel_activation_pending':h['kernel_activation_pending']} for h in d['hosts']]}))
