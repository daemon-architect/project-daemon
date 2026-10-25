import pathlib,sys,json,subprocess,tempfile,os,signal,time
v={'rules':pathlib.Path(__file__).with_name('daemon-monitoring-supervision.yml').read_text(),'tests':pathlib.Path(__file__).with_name('alert-tests.yml').read_text()};p=pathlib.Path('/etc/prometheus/rules/daemon-monitoring-supervision.yml');assert not p.exists()
with tempfile.TemporaryDirectory(prefix='daemon-monitoring-') as d:
 d=pathlib.Path(d);(d/p.name).write_text(v['rules']);(d/'alert-tests.yml').write_text(v['tests'])
 for args in [['/opt/promtool','check','rules',str(d/p.name)],['/opt/promtool','test','rules',str(d/'alert-tests.yml')]]:subprocess.run(args,cwd=d,check=True,capture_output=True,timeout=30)
 p.write_text(v['rules']);p.chmod(0o644)
 try:
  subprocess.run(['/opt/promtool','check','config','/etc/prometheus/prometheus.yml'],check=True,capture_output=True,timeout=30)
  pid=int(subprocess.check_output(['systemctl','show','prometheus','-p','MainPID','--value'],text=True));assert pid>1;os.kill(pid,signal.SIGHUP)
 except Exception:p.unlink(missing_ok=True);raise
print(json.dumps({'rules_installed':True,'rules_validated':True,'synthetic_healthy_case_passed':True,'reload_signal_sent':True,'prometheus_restarted':False}))
