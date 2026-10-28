#!/usr/bin/python3
import pathlib,json,sys,subprocess,time,hashlib
v=json.load(sys.stdin);p=pathlib.Path('/opt/daemon/scripts/daemon-argus-detection-bridge.py')
assert hashlib.sha256(p.read_bytes()).hexdigest()==v['before_sha256'],'Review changed source before upgrading'
assert '<ARGUS_ADDRESS>' not in v['source'],'Render the protected local address first'
assert subprocess.check_output(['systemctl','show','daemon-argus-detection-bridge.service','-p','ActiveState','--value'],text=True).strip() not in ['active','activating','deactivating'],'Wait for the current bridge pass'
cp=pathlib.Path('/var/backups/daemon')/('argus-bridge-durability-'+str(time.time_ns()));cp.mkdir(parents=True,mode=0o700);(cp/'worker').write_bytes(p.read_bytes());(cp/'worker').chmod(0o600)
compile(v['source'],str(p),'exec');q=p.with_name(p.name+'.new');q.write_text(v['source']);q.chmod(p.stat().st_mode&0o777);q.replace(p)
subprocess.run(['systemctl','start','daemon-argus-detection-bridge.service'],capture_output=True,check=True,timeout=50)
r=json.loads(pathlib.Path('/opt/daemon/state/argus/detection-bridge-current.json').read_text());print(json.dumps({'deployed':True,'checkpoint':str(cp),'pending_bytes':r.get('collection',{}).get('pending_bytes'),'execution_allowed':r['execution_allowed']}))
