import pathlib,sys,json,hashlib,shutil,time,subprocess
v={'helper':pathlib.Path(__file__).with_name('monitoring_metrics.py').read_text()};p=pathlib.Path('/opt/daemon/scripts/daemon-control-exporter.py');s=p.read_text();assert hashlib.sha256(p.read_bytes()).hexdigest()=='908a18e51ca5cb45c0fbac80dd840d4da60a315e9cf60216465b8ae5f7ff713b'
helper=p.with_name('monitoring_metrics.py');assert not helper.exists();cp=pathlib.Path('/var/backups/daemon')/('independent-monitoring-'+str(time.time_ns()));cp.mkdir(mode=0o700);shutil.copy2(p,cp/p.name)
old='    return "\\n".join(lines) + "\\n"';assert s.count(old)==1
new='    from monitoring_metrics import metrics as monitoring_metrics\n    lines.extend(monitoring_metrics(read_json("/opt/daemon/state/phoenix/coverage-freshness-current.json")))\n'+old;s=s.replace(old,new);compile(s,str(p),'exec');compile(v['helper'],str(helper),'exec')
try:
 helper.write_text(v['helper']);helper.chmod(0o644);p.write_text(s)
 subprocess.run(['systemctl','restart','daemon-control-exporter.service'],check=True,capture_output=True,timeout=30)
 assert subprocess.check_output(['systemctl','is-active','daemon-control-exporter.service'],text=True).strip()=='active'
except Exception:
 shutil.copy2(cp/p.name,p);helper.unlink(missing_ok=True);subprocess.run(['systemctl','restart','daemon-control-exporter.service'],capture_output=True,timeout=30);raise
print(json.dumps({'exporter_updated':True,'checkpoint':str(cp),'application_restarts':False}))
