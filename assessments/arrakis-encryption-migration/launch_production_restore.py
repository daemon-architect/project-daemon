import pathlib,json,sys
sys.path.insert(0,'/home/operator/daemon-ops');import tls_logging as t
b=pathlib.Path(__file__).parent;c=json.loads((b/'production-restore-control.json').read_text());r=json.loads((b/'production-restore-staging.json').read_text());assert r['state']=='STAGED'
worker=(b/'production_restore_worker.py').read_text().replace("'51200'","'102400'");compile(worker,'worker.py','exec')
args={'worker':worker,'archive':'/mnt/pve/backup-caladan/'+c['folder']+'/'+r['archive_name'],'sha256':r['sha256']}
code=r"""import sys,json,pathlib,subprocess,os
v=json.load(sys.stdin);os.umask(0o077)
assert pathlib.Path(v['archive']).is_file(),'Staged archive unavailable'
assert not pathlib.Path('/etc/pve/qemu-server/995.conf').exists(),'Restore VMID occupied'
p=pathlib.Path('/var/lib/daemon/production-recovery-restore-test');p.mkdir(mode=0o700,exist_ok=True)
assert not (p/'current.json').exists(),'Previous restore state requires review'
(p/'worker.py').write_text(v['worker']);(p/'worker.py').chmod(0o600)
(p/'input.json').write_text(json.dumps({k:v[k] for k in ['archive','sha256']}));(p/'input.json').chmod(0o600)
r=subprocess.run(['systemd-run','--unit=daemon-production-recovery-restore','--property=RuntimeMaxSec=2400','--property=StandardOutput=null','--property=StandardError=null','python3',str(p/'worker.py')],capture_output=True,text=True)
assert r.returncode==0,'Restore worker did not start'
print(json.dumps({'started':True,'source':'encrypted recovery snapshot','isolated_test_vmid':995,'production_guest_modified':False}))
"""
try: print(json.dumps(t.host('forge',code,args,timeout=40)))
except Exception:print('Restore launch failed; cutover remains blocked.');raise SystemExit(1)
