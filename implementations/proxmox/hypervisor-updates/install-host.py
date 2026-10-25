#!/usr/bin/python3
# Run as root on the specified target; no remote administration helper required.
import argparse,pathlib,os
assert os.geteuid()==0,'Run as root'
parser=argparse.ArgumentParser()
parser.add_argument('--name',required=True,choices=['forge-01','forge-02']);parser.add_argument('--public-key-file',required=True);args=parser.parse_args();root=pathlib.Path(__file__).resolve().parent
import sys,json,pathlib,socket,subprocess,time,os
v={'name':args.name,'public_key':pathlib.Path(args.public_key_file).read_text().strip(),'worker':(root/'worker.py').read_text(),'observer':(root/'observe.py').read_text()};assert socket.gethostname()==v['name'];os.umask(0o077)
cp=pathlib.Path('/var/backups/daemon')/('hypervisor-updates-'+str(time.time_ns()));cp.mkdir(parents=True,mode=0o700)
files={'/usr/local/sbin/daemon-hypervisor-update':v['worker'],'/usr/local/lib/daemon/hypervisor-observe.py':v['observer']}
for name,source in files.items():
 compile(source,name,'exec');p=pathlib.Path(name);p.parent.mkdir(parents=True,exist_ok=True)
 if p.exists():(cp/p.name).write_bytes(p.read_bytes())
 p.write_text(source);p.chmod(0o700)
p=pathlib.Path('/etc/daemon');p.mkdir(exist_ok=True);(p/'hypervisor-updates.json').write_text(json.dumps({'hostname':v['name'],'machine_id':pathlib.Path('/etc/machine-id').read_text().strip()}))
a=pathlib.Path('/root/.ssh/authorized_keys');old=a.read_text();(cp/'authorized_keys').write_text(old);pub=v['public_key'];assert pub.startswith('ssh-ed25519 ')
line='from="192.168.80.23",restrict,command="/usr/local/sbin/daemon-hypervisor-update" '+pub
if pub not in old:a.open('a').write('\n'+line+'\n')
else:assert line in old,'Existing key has different authorization'
p=subprocess.run(['/usr/local/sbin/daemon-hypervisor-update'],input=json.dumps({'action':'observe'}),capture_output=True,text=True,timeout=45);assert p.returncode==0,'Read-only observation failed'
d=json.loads(p.stdout);print(json.dumps({'name':v['name'],'observation':d,'host_public_key':pathlib.Path('/etc/ssh/ssh_host_ed25519_key.pub').read_text().strip(),'checkpoint':str(cp)}))
