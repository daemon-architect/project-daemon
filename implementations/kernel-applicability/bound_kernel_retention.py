"""Restore the existing DNF retention policy; no package transaction is executed."""
import pathlib,subprocess,json,time,shutil,hashlib,ast
p=pathlib.Path('/usr/local/libexec/daemon-reviewed-package-fixes.py');assert p.is_file() and not p.is_symlink() and p.stat().st_uid==0
s=p.read_text();old="'--setopt=installonly_limit=0',";assert s.count(old)==1,'Unexpected updater source; review required'
probe="import dnf,json;b=dnf.Base();b.conf.read();print(json.dumps({'limit':b.conf.installonly_limit,'protect_running':b.conf.protect_running_kernel}))"
c=json.loads(subprocess.check_output(['python3','-c',probe],text=True));assert c['limit']==3 and c['protect_running'] is True
new=s.replace(old,'',1);compile(new,str(p),'exec')
cp=pathlib.Path('/var/lib/daemon/security-hardening')/('kernel-retention-'+str(time.time_ns()));cp.mkdir(parents=True,mode=0o700);shutil.copy2(p,cp/p.name);p.write_text(new)
r={'configured_kernel_limit':3,'running_kernel_protected':True,'unlimited_override_removed':True,'package_transaction_executed':False,'before_sha256':hashlib.sha256(s.encode()).hexdigest(),'after_sha256':hashlib.sha256(new.encode()).hexdigest(),'checkpoint':str(cp)};(cp/'receipt.json').write_text(json.dumps(r,indent=2));print(json.dumps(r))
