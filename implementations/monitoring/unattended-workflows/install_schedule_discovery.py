#!/usr/bin/env python3
"""Update the existing read-only probe only; never create units, keys or recovery policy."""
import argparse,hashlib,json,os,pathlib,re,shutil,subprocess,time
TARGET=pathlib.Path('/usr/local/lib/daemon/automation_probe.py')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def install(source,expected):
 if os.geteuid()!=0:raise SystemExit('Run as root on an existing authorized probe host')
 assert TARGET.is_file() and not TARGET.is_symlink(),'Existing regular probe required'
 data=source.read_bytes();compile(data,str(TARGET),'exec');new=hashlib.sha256(data).hexdigest()
 if digest(TARGET)==new:return {'state':'already_current','sha256':new}
 assert digest(TARGET)==expected,'Baseline differs; inspect before replacing'
 root=pathlib.Path('/var/backups/daemon')/('schedule-discovery-'+str(time.time_ns()));root.mkdir(mode=0o700,parents=True)
 shutil.copy2(TARGET,root/TARGET.name)
 (root/'manifest.json').write_text(json.dumps({'target':str(TARGET),'before':expected,'after':new}))
 tmp=TARGET.with_name(TARGET.name+'.new');tmp.write_bytes(data);tmp.chmod(TARGET.stat().st_mode&0o777);tmp.replace(TARGET)
 if pathlib.Path('/usr/sbin/restorecon').exists():subprocess.run(['/usr/sbin/restorecon',str(TARGET)],check=True,capture_output=True)
 assert digest(TARGET)==new
 return {'state':'installed','checkpoint':str(root),'sha256':new,'restart_performed':False}
def rollback(root):
 if os.geteuid()!=0:raise SystemExit('Run as root')
 root=root.resolve();assert root.parent==pathlib.Path('/var/backups/daemon') and root.name.startswith('schedule-discovery-')
 v=json.loads((root/'manifest.json').read_text());assert v['target']==str(TARGET) and digest(TARGET)==v['after'],'Concurrent change; rollback stopped'
 original=root/TARGET.name;assert digest(original)==v['before'];compile(original.read_bytes(),str(TARGET),'exec')
 tmp=TARGET.with_name(TARGET.name+'.rollback');shutil.copy2(original,tmp);tmp.replace(TARGET)
 if pathlib.Path('/usr/sbin/restorecon').exists():subprocess.run(['/usr/sbin/restorecon',str(TARGET)],check=True,capture_output=True)
 return {'state':'rolled_back','sha256':digest(TARGET),'restart_performed':False}
if __name__=='__main__':
 p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument('--apply',type=pathlib.Path);g.add_argument('--rollback',type=pathlib.Path);p.add_argument('--expected-sha256');a=p.parse_args()
 if a.apply and (not a.expected_sha256 or not re.fullmatch(r'[a-f0-9]{64}',a.expected_sha256)):p.error('--apply requires an inspected --expected-sha256')
 print(json.dumps(install(a.apply,a.expected_sha256) if a.apply else rollback(a.rollback)))
