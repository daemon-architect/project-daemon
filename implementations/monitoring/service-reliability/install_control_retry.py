#!/usr/bin/python3
"""Retain vendor boot behavior while adding bounded retries and metadata ordering."""
import pathlib,json,subprocess,time,hashlib
units={'salt-master.service':'''[Unit]
Wants=network-online.target
After=network-online.target
StartLimitIntervalSec=900
StartLimitBurst=3
[Service]
Restart=on-failure
RestartSec=30s
''','so-boot-highstate.service':'''[Unit]
Wants=so-boot-mine-update.service
After=so-boot-mine-update.service
StartLimitIntervalSec=1800
StartLimitBurst=3
[Service]
Restart=on-failure
RestartSec=120s
'''}
def props(n):return dict(x.split('=',1) for x in subprocess.check_output(['systemctl','show',n,'-p','ActiveState','-p','MainPID','-p','Restart','-p','StartLimitBurst','-p','RestartUSec','-p','Wants','-p','After'],text=True).splitlines() if '=' in x)
before=props('salt-master.service');assert before['ActiveState']=='active'
for unit in units:
 p=pathlib.Path('/etc/systemd/system')/(unit+'.d')/'80-daemon-boot-retry.conf';assert not p.exists(),'Review existing owned drop-in first'
cp=pathlib.Path('/var/backups/daemon')/('argus-control-retry-'+str(time.time_ns()));cp.mkdir(mode=0o700,parents=True)
for unit,body in units.items():
 p=pathlib.Path('/etc/systemd/system')/(unit+'.d')/'80-daemon-boot-retry.conf';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(body);p.chmod(0o644)
(cp/'scope.json').write_text(json.dumps({'created_dropins':[str(pathlib.Path('/etc/systemd/system')/(n+'.d')/'80-daemon-boot-retry.conf') for n in units],'prior_effective_master':before},indent=2));(cp/'scope.json').chmod(0o600)
subprocess.run(['systemd-analyze','verify',*units],capture_output=True,check=True,timeout=20);subprocess.run(['systemctl','daemon-reload'],capture_output=True,check=True,timeout=20);after=props('salt-master.service');assert after['MainPID']==before['MainPID'] and after['ActiveState']=='active' and after['Restart']=='on-failure' and after['StartLimitBurst']=='3';high=props('so-boot-highstate.service');assert 'so-boot-mine-update.service' in high['Wants'] and 'so-boot-mine-update.service' in high['After']
print(json.dumps({'deployed':True,'checkpoint':str(cp),'master_process_unchanged':True,'master_retry_delay':after['RestartUSec'],'master_retry_burst':after['StartLimitBurst'],'highstate_metadata_order_enforced':True,'highstate_retry_delay':high['RestartUSec'],'highstate_apply_requested':False}))
