"""Controller-only integration; run beside reviewed local_copy_incidents.py."""
import ast,pathlib,time,subprocess
p=pathlib.Path('/usr/local/sbin/daemon-caladan-network');s=p.read_text()
values=[n.value for n in ast.walk(ast.parse(s)) if isinstance(n,ast.Constant) and isinstance(n.value,str) and '/arrakis-local-encryption/current.json' in n.value and 'print(json.dumps(r))' in n.value]
assert len(values)==1
old=values[0];assert 'acceptance-watcher.json' not in old,'Already installed or requires review'
new=old.replace('print(json.dumps(r))',"q=pathlib.Path('/var/lib/daemon/arrakis-local-encryption/acceptance-watcher.json')\nif q.exists():\n a=json.loads(q.read_text());r['acceptance_state']=a.get('state');r['acceptance_observed_at']=a.get('observed_at')\nprint(json.dumps(r))")
assert s.count(repr(old))==1
updated=s.replace(repr(old),repr(new));compile(updated,str(p),'exec')
m=pathlib.Path('/usr/local/sbin/local_copy_incidents.py');module=pathlib.Path(__file__).with_name('local_copy_incidents.py').read_text();compile(module,str(m),'exec')
cp=pathlib.Path('/var/backups/daemon/encryption-acceptance-'+str(time.time_ns()));cp.mkdir(mode=0o700)
(cp/p.name).write_text(s);(cp/m.name).write_text(m.read_text());p.write_text(updated);m.write_text(module)
for name in ['daemon-caladan-network','daemon-phoenix-model']:
 r=subprocess.run(['python3','/usr/local/sbin/'+name],capture_output=True,timeout=60)
 assert r.returncode==0,'Collector refresh failed; inspect locally and restore checkpoint if required'
