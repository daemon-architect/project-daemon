#!/usr/bin/env python3
"""Extend the existing freshness supervisor; do not restart application services."""
import ast,hashlib,json,pathlib,shutil,subprocess,time
EXPECTED='61f8be4eaa13331b2ac3c5d215f7acfe7f66133d339e115fa96c0c726456ae10'
EXTRA=[
 ('plex_usage','plex-usage-current.json','daemon-plex-usage',180,[]),
 ('plex_health','plex-current.json','daemon-plex-health',420,[]),
 ('media_health','media-automation-current.json','daemon-media-health',420,[]),
 ('media_pipeline','media-pipeline-current.json','daemon-media-pipeline-health',420,[]),
 ('inventory','inventory-current.json','phoenix-inventory',240,[]),
 ('network_paths','cerberus-current.json','phoenix-cerberus-observer',180,[]),
 ('storage','arrakis-current.json','phoenix-arrakis',300,[]),
 ('scanner','scanner-current.json','phoenix-scanner',300,[]),
 ('defense_checks','defense-health-current.json','daemon-defense-health',900,[])]
def patch(s):
 tree=ast.parse(s);n=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='TARGETS' for t in n.targets));targets=ast.literal_eval(n.value)
 names={x[0] for x in targets};assert not names.intersection(x[0] for x in EXTRA)
 old=ast.get_source_segment(s,n);s=s.replace(old,'TARGETS='+repr(targets+EXTRA),1)
 old="if active!='active' or enabled!='enabled':issues.append({'source':'schedule','reason':'expected timer is not enabled and active'})"
 new=old+"\n   _,timer_state=command(['systemctl','show',unit+'.timer','-p','SubState','--value'])\n   _,service_state=command(['systemctl','is-active',unit+'.service'])\n   stranded=timer_state=='elapsed' and service_state not in ['active','activating','reloading']\n   if stranded:issues.append({'source':'schedule','reason':'timer elapsed without a running collector'})"
 assert s.count(old)==1;s=s.replace(old,new)
 old="timer_rc,_=command(['systemctl','enable','--now',unit+'.timer'])"
 new=old+"\n     if stranded and timer_rc==0:timer_rc,_=command(['systemctl','restart',unit+'.timer'])"
 assert s.count(old)==1;s=s.replace(old,new)
 s=s.replace("'limit':'Checks collector output and nested timestamps, not every browser session or full security compliance.'","'limit':'Checks security, media, network and storage evidence and schedules; recovery only refreshes collectors. Application faults remain visible; no host or application restarts.'")
 compile(s,'watchdog','exec');return s

def main():
 p=pathlib.Path('/usr/local/sbin/daemon-coverage-freshness');s=p.read_text();assert hashlib.sha256(p.read_bytes()).hexdigest()==EXPECTED
 new=patch(s)
 def run(*a):return subprocess.check_output(a,text=True,stderr=subprocess.PIPE,timeout=120).strip()
 for _,_,u,_,_ in EXTRA:
  assert run('systemctl','show',u+'.service','-p','Type','--value')=='oneshot'
  assert run('systemctl','show',u+'.timer','-p','LoadState','--value')=='loaded'
 cp=pathlib.Path('/var/backups/daemon')/('monitoring-recovery-'+str(time.time_ns()));cp.mkdir(mode=0o700);shutil.copy2(p,cp/p.name)
 override=pathlib.Path('/etc/systemd/system/daemon-plex-usage.timer.d/70-completion-schedule.conf');assert not override.exists()
 try:
  p.write_text(new);p.chmod(0o700)
  override.parent.mkdir(exist_ok=True);override.write_text('[Timer]\nOnUnitActiveSec=\nOnUnitInactiveSec=30s\n');override.chmod(0o644)
  run('systemctl','daemon-reload');run('systemctl','restart','daemon-plex-usage.timer')
  run('systemctl','start','daemon-coverage-freshness.service')
 except Exception:
  shutil.copy2(cp/p.name,p);override.unlink(missing_ok=True);run('systemctl','daemon-reload');raise
 print(json.dumps({'checkpoint':str(cp),'additional_sources':len(EXTRA),'application_restarts':False,'timer_completion_schedule':True,'supervisor_updated':True}))
if __name__=='__main__':main()
