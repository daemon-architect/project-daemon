"""Compare the installed identity across a real graceful reboot, without exporting keys."""
import json,pathlib,sys
sys.path.insert(0,'/home/operator/daemon-ops');import tls_logging as t
B=pathlib.Path(__file__).parent
CODE=r'''import subprocess,json,pathlib
b=pathlib.Path('/var/lib/daemon/git-stable-identity');before=json.loads((b/'before.json').read_text())['identity']
probe="""import pathlib,json,hashlib,time,subprocess
boot=time.time()-float(pathlib.Path('/proc/uptime').read_text().split()[0]);s=pathlib.Path('/var/lib/cloud/instance/sem/config_ssh');p=subprocess.run(['cloud-init','status','--format=json'],capture_output=True,text=True,timeout=10)
try:status=json.loads(p.stdout).get('status')
except ValueError:status='unavailable'
print(json.dumps({'instance_id':pathlib.Path('/var/lib/cloud/data/instance-id').read_text().strip(),'key_hash':hashlib.sha256(pathlib.Path('/etc/ssh/ssh_host_ed25519_key.pub').read_bytes()).hexdigest(),'boot_id':pathlib.Path('/proc/sys/kernel/random/boot_id').read_text().strip(),'ssh_module_reran':s.exists() and s.stat().st_mtime>=boot-5,'cloud_init_status':status,'instance_count':len(list(pathlib.Path('/var/lib/cloud/instances').glob('*')))}))"""
p=subprocess.run(['qm','guest','exec','541','--','/usr/bin/python3','-c',probe],capture_output=True,text=True,timeout=25);d=json.loads(p.stdout);assert d.get('exitcode')==0;after=json.loads(d['out-data'])
out={'boot_changed':before['boot_id']!=after['boot_id'],'instance_id_unchanged':before['instance_id']==after['instance_id'],'ssh_host_key_unchanged':before['key_hash']==after['key_hash'],'ssh_initialization_reran':after['ssh_module_reran'],'cloud_init_status':after['cloud_init_status'],'instance_count':after['instance_count']}
out['pass']=out['boot_changed'] and out['instance_id_unchanged'] and out['ssh_host_key_unchanged'] and not out['ssh_initialization_reran'] and out['cloud_init_status']=='done'
(b/'verification.json').write_text(json.dumps(out,indent=2));print(json.dumps(out))
'''
if __name__=='__main__':
 r=t.host('forge',CODE,timeout=35);(B/'git-stable-identity-verification.json').write_text(json.dumps(r,indent=2));print(json.dumps(r))
