import pathlib,json,sys,hashlib,time,shutil,os,subprocess
v=json.load(sys.stdin);p=pathlib.Path('/usr/local/sbin/daemon-coverage-receipts');assert hashlib.sha256(p.read_bytes()).hexdigest()==v['old_sha']
cp=pathlib.Path('/var/lib/daemon/coverage-guard')/('collector-delivery-'+str(time.time_ns()));cp.mkdir(mode=0o700);shutil.copy2(p,cp/p.name)
q=pathlib.Path('/usr/local/libexec/daemon-delivery-query.py');assert not q.exists();q.parent.mkdir(parents=True,exist_ok=True)
for text,target in [(v['query'],q),(v['collector'],p)]:
 compile(text,str(target),'exec');tmp=target.with_suffix('.upgrade');tmp.write_text(text);tmp.chmod(0o700);os.replace(tmp,target)
try:
 r=subprocess.run(['systemctl','start','daemon-coverage-receipts.service'],capture_output=True,text=True,timeout=95);assert r.returncode==0
 data=json.loads(pathlib.Path('/opt/daemon/state/phoenix/coverage-remediation-current.json').read_text());assert len(data['hosts'])==10
except Exception:
 tmp=p.with_suffix('.upgrade');tmp.write_bytes((cp/p.name).read_bytes());tmp.chmod(0o700);os.replace(tmp,p);q.unlink();raise
print(json.dumps({'installed':True,'checkpoint':str(cp),'collector_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'query_sha256':hashlib.sha256(q.read_bytes()).hexdigest(),'summary':data['delivery_summary'],'host_states':{x['name']:{'collection':x['collection_state'],'delivery':x['delivery']['state']} for x in data['hosts']},'observed_at':data['observed_at'],'service_result':subprocess.check_output(['systemctl','show','daemon-coverage-receipts.service','-p','Result','-p','ExecMainStatus','-p','ExecMainStartTimestamp'],text=True)}))
