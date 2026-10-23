import pathlib,json,sys,hashlib,time,shutil,os,subprocess
v=json.load(sys.stdin);p=pathlib.Path('/usr/local/sbin/daemon-coverage-guard');assert hashlib.sha256(p.read_bytes()).hexdigest()==v['old_sha'];compile(v['worker'],str(p),'exec')
cp=pathlib.Path('/var/lib/daemon/coverage-guard')/('delivery-upgrade-'+str(time.time_ns()));cp.mkdir(mode=0o700);shutil.copy2(p,cp/p.name)
config=pathlib.Path('/var/ossec/etc/ossec.conf');before=hashlib.sha256(config.read_bytes()).hexdigest();old=p.read_bytes();tmp=p.with_suffix('.upgrade');tmp.write_text(v['worker']);tmp.chmod(0o700);os.replace(tmp,p)
try:
 r=subprocess.run(['systemctl','start','daemon-coverage-guard.service'],capture_output=True,text=True,timeout=125);assert r.returncode==0
 state=json.loads(pathlib.Path('/var/lib/daemon/coverage-guard/current.json').read_text());assert state['state']=='healthy';assert state['delivery_probe']['submitted'];assert before==hashlib.sha256(config.read_bytes()).hexdigest()
except Exception:
 tmp.write_bytes(old);tmp.chmod(0o700);os.replace(tmp,p);raise
print(json.dumps({'upgraded':True,'checkpoint':str(cp),'worker_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'probe_submitted':state['delivery_probe']['submitted'],'observed_at':state['observed_at'],'probe_started_at':state['delivery_probe']['started_at'],'configuration_unchanged':True,'changes':state['changes']}))
