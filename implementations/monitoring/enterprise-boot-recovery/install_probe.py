#!/usr/bin/python3
# Root entry point extracted from the reviewed deployment orchestration.
import pathlib,json,sys,subprocess,time,hashlib,os
v=json.load(sys.stdin);p=pathlib.Path('/usr/local/lib/daemon/automation_probe.py');assert hashlib.sha256(p.read_bytes()).hexdigest()==v['before_sha256'],'Probe changed since review'
cp=pathlib.Path('/var/backups/daemon')/('native-recovery-observation-'+str(time.time_ns()));cp.mkdir(parents=True,mode=0o700);(cp/'automation_probe.py').write_bytes(p.read_bytes())
config=pathlib.Path('/etc/daemon/autonomy-targets.json');(cp/'autonomy-targets.json').write_bytes(config.read_bytes());(cp/'autonomy-targets.json').chmod(0o600);rows=json.loads(config.read_text());changed=0
for r in rows:
 if r.get('name')!='FORGE-01':continue
  # Only the now-obsolete exemption is removed; other policy exceptions remain.
 original=r.get('timer_exceptions',[]);new=[x for x in original if not (x.get('unit')=='daemon-media-boot-recovery.timer' and x.get('kind')=='boot_window')];changed+=len(original)-len(new);r['timer_exceptions']=new
assert changed==1,'Expected exactly one obsolete boot-window exception'
compile(v['source'],str(p),'exec');q=p.with_suffix('.new');q.write_text(v['source']);q.chmod(p.stat().st_mode&0o777);q.replace(p);q=config.with_suffix('.tmp');q.write_text(json.dumps(rows,indent=2));q.chmod(config.stat().st_mode&0o777);q.replace(config)
# The existing observer transports this source to registered hosts; no agent/key change.
print(json.dumps({'deployed':True,'checkpoint':str(cp),'obsolete_boot_window_exemptions_removed':changed,'probe_sha256':hashlib.sha256(v['source'].encode()).hexdigest()}))
