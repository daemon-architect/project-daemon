#!/usr/bin/python3
import pathlib,time,subprocess,json
p=pathlib.Path('/usr/local/sbin/daemon-coverage-freshness');s=p.read_text();needle='TARGETS=[\n';entry=" ('hypervisor_updates','hypervisor-updates-current.json','daemon-hypervisor-update-observer',900,[]),\n"
if entry not in s:
 assert s.count(needle)==1
 cp=pathlib.Path('/opt/daemon/phoenix/checkpoints')/('hypervisor-observer-watchdog-'+str(time.time_ns()));cp.mkdir(mode=0o700);(cp/p.name).write_text(s)
 s=s.replace(needle,needle+entry,1);compile(s,str(p),'exec');p.write_text(s)
subprocess.run(['systemctl','start','daemon-coverage-freshness.service'],check=True,capture_output=True,timeout=60)
d=json.loads(pathlib.Path('/opt/daemon/state/phoenix/coverage-freshness-current.json').read_text());row=next(x for x in d['checks'] if x['name']=='hypervisor_updates');print(json.dumps({'observer_watchdog':row['state'],'action':row['action']}))
