"""Pin the existing installed Git VM identity without changing users or network data."""
import json,pathlib,sys
sys.path.insert(0,'/home/operator/daemon-ops');import tls_logging as t
B=pathlib.Path(__file__).parent
CODE=r'''import subprocess,json,pathlib,os,re,time,hashlib
os.umask(0o077);b=pathlib.Path('/var/lib/daemon/git-stable-identity');assert not b.exists();b.mkdir(parents=True)
def run(args,timeout=45):return subprocess.check_output(args,text=True,stderr=subprocess.PIPE,timeout=timeout).strip()
def guest(code):
 d=json.loads(run(['qm','guest','exec','541','--','/usr/bin/python3','-c',code]));assert d.get('exitcode')==0;return json.loads(d['out-data'])
c=json.loads(run(['pvesh','get','/nodes/forge-01/qemu/541/config','--output-format','json']));assert c.get('name')=='DAEMON-GIT-01' and not c.get('template')
original=c.get('cicustom','');parts=dict(x.split('=',1) for x in original.split(',') if '=' in x);assert 'meta' not in parts
v=guest("import pathlib,json,hashlib;print(json.dumps({'instance_id':pathlib.Path('/var/lib/cloud/data/instance-id').read_text().strip(),'key_hash':hashlib.sha256(pathlib.Path('/etc/ssh/ssh_host_ed25519_key.pub').read_bytes()).hexdigest(),'boot_id':pathlib.Path('/proc/sys/kernel/random/boot_id').read_text().strip()}))")
assert re.fullmatch('[A-Za-z0-9._:-]+',v['instance_id'])
(b/'before.json').write_text(json.dumps({'cicustom':original,'identity':v}))
metadata='daemon-seed:snippets/git-541-stable-meta.yaml';p=pathlib.Path(run(['pvesm','path',metadata]));assert not p.exists();p.write_text('instance-id: '+v['instance_id']+'\n');p.chmod(0o600)
parts['meta']=metadata;updated=','.join(k+'='+val for k,val in parts.items())
try:
 run(['qm','set','541','--cicustom',updated]);run(['qm','cloudinit','update','541'])
 current=json.loads(run(['pvesh','get','/nodes/forge-01/qemu/541/config','--output-format','json']))
 assert current['cicustom']==updated
 assert all(current.get(k)==val for k,val in c.items() if k not in ['digest','cicustom'])
 (b/'applied.json').write_text(json.dumps({'stable_instance_metadata':True,'user_and_network_configuration_unchanged':True,'metadata_file':str(p)}))
 print(json.dumps({'stable_instance_metadata':True,'user_and_network_configuration_unchanged':True,'reboot_pending':True,'checkpoint':str(b)}))
except Exception:
 run(['qm','set','541','--cicustom',original]);run(['qm','cloudinit','update','541']);raise
'''
if __name__=='__main__':
 r=t.host('forge',CODE,timeout=90);(B/'git-stable-identity-installation.json').write_text(json.dumps(r,indent=2));print(json.dumps(r))
