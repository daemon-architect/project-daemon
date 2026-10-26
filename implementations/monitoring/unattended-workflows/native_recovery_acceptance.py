"""Isolated root-only systemd acceptance; deliberately fails a temporary test service."""
import sys,json,pathlib,subprocess,time,shutil
v={'source':pathlib.Path(__file__).with_name('application_recovery.py').read_text()};root=pathlib.Path('/run/daemon-autonomy-recovery-test');assert not root.exists();root.mkdir(mode=0o700)
unit='daemon-autonomy-recovery-test.service';path=pathlib.Path('/run/systemd/system')/unit;assert not path.exists()
(root/'worker.py').write_text("import pathlib,sys\np=pathlib.Path('/run/daemon-autonomy-recovery-test/count');n=int(p.read_text())+1 if p.exists() else 1;p.write_text(str(n));sys.exit(1 if n%2 else 0)\n")
(root/'recovery.py').write_text(v['source']);(root/'policy.json').write_text(json.dumps([{'unit':unit}]))
path.write_text('[Unit]\nDescription=Isolated autonomy recovery acceptance fixture\n[Service]\nType=oneshot\nRemainAfterExit=yes\nExecStart=/usr/bin/python3 /run/daemon-autonomy-recovery-test/worker.py\n')
def run(a,check=True):return subprocess.run(a,capture_output=True,text=True,check=check,timeout=30)
def recovery():return run(['python3',str(root/'recovery.py'),'--config',str(root/'policy.json'),'--state',str(root/'state')])
result={}
try:
 run(['systemctl','daemon-reload']);first=run(['systemctl','start',unit],False);assert first.returncode!=0
 time.sleep(121)
 recovery();state=run(['systemctl','is-active',unit]).stdout.strip();assert state=='active' and (root/'count').read_text()=='2';result['failed_service_recovered']=True
 run(['systemctl','stop',unit]);recovery();assert (root/'count').read_text()=='2';result['manual_stop_preserved']=True
 run(['systemctl','start',unit],False);assert (root/'count').read_text()=='3'
 time.sleep(121)
 (root/'state/attempts.json').write_text(json.dumps({unit:[time.time()-3000,time.time()-2000,time.time()-1000]}));recovery();receipt=json.loads((root/'state/current.json').read_text());assert receipt['checks'][0]['action']=='daily_budget_exhausted' and (root/'count').read_text()=='3';result['budget_blocks_further_start']=True
 print(json.dumps(result))
finally:
 run(['systemctl','stop',unit],False);run(['systemctl','reset-failed',unit],False);path.unlink();run(['systemctl','daemon-reload']);shutil.rmtree(root)
