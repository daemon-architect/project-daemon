import pathlib,json,sys,subprocess,time,shutil
v=json.load(sys.stdin);assert v['role'] in ['ctrl','log','mon','ca','forge','plex','media','download','git','ops']
assert pathlib.Path('/var/ossec/bin/wazuh-logcollector').is_file()
compile(v['worker'],'coverage-guard','exec')
root=pathlib.Path('/var/lib/daemon/coverage-guard');root.mkdir(parents=True,exist_ok=True,mode=0o700)
p=pathlib.Path('/usr/local/sbin/daemon-coverage-guard')
if p.exists():shutil.copy2(p,root/('worker.before.'+str(int(time.time()))))
p.write_text(v['worker']);p.chmod(0o700)
p=pathlib.Path('/etc/daemon');p.mkdir(mode=0o700,exist_ok=True);p=p/'coverage-guard.json';p.write_text(json.dumps({'name':v['name'],'role':v['role'],'machine_id':pathlib.Path('/etc/machine-id').read_text().strip()}));p.chmod(0o600)
units={'daemon-coverage-guard.service':'''[Unit]
Description=Validated and rate-limited Wazuh collection recovery
After=wazuh-agent.service
[Service]
Type=oneshot
ExecStart=/usr/bin/python3 /usr/local/sbin/daemon-coverage-guard
TimeoutStartSec=120
UMask=0077
Nice=10
CPUQuota=20%
MemoryMax=192M
NoNewPrivileges=yes
PrivateTmp=yes
ProtectHome=yes
ProtectSystem=strict
ReadWritePaths=/var/lib/daemon/coverage-guard /var/ossec/etc /var/ossec/logs /var/ossec/queue /var/ossec/var /etc/systemd/system /run
RestrictAddressFamilies=AF_UNIX
IPAddressDeny=any
''','daemon-coverage-guard.timer':'''[Unit]
Description=Check and recover Enterprise Wazuh collection every five minutes
[Timer]
OnBootSec=5min
OnUnitActiveSec=5min
RandomizedDelaySec=60
[Install]
WantedBy=timers.target
'''}
for name,text in units.items():(pathlib.Path('/etc/systemd/system')/name).write_text(text)
subprocess.run(['systemctl','daemon-reload'],check=True,capture_output=True)
subprocess.run(['systemctl','enable','--now','daemon-coverage-guard.timer'],check=True,capture_output=True)
p=subprocess.run(['systemctl','start','daemon-coverage-guard.service'],capture_output=True,text=True,timeout=125)
try:r=json.loads((root/'current.json').read_text())
except (OSError,ValueError):r={'state':'unavailable'}
print(json.dumps({'name':v['name'],'installed':True,'initial_check_exit':p.returncode,'state':r.get('state'),'changes':r.get('changes',[]),'reason':r.get('reason'),'timer_active':subprocess.run(['systemctl','is-active','--quiet','daemon-coverage-guard.timer']).returncode==0}))
