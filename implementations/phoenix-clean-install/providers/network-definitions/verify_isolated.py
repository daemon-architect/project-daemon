#!/usr/bin/python3
"""Run as root only on the owned NIC-free test candidate after site installation."""
import subprocess,json,pathlib,sys,time,hashlib
root=pathlib.Path('/root/phoenix-kit/providers/network-definitions');target=pathlib.Path('/opt/daemon/state/phoenix/network-topology.json')
q=subprocess.run(['python3',str(root/'install_site.py'),'--source',str(root/'site.example.json'),'--check'],capture_output=True,text=True,check=True,timeout=20);d=json.loads(target.read_text());sys.path.insert(0,'/opt/daemon/phoenix/api');import infrastructure_inventory
inventory=infrastructure_inventory.inventory();checks=[]
def check(name,passed):checks.append({'name':name,'passed':bool(passed)})
check('Five explicit site definitions',len(d['zones'])==5 and len({z['environment'] for z in d['zones']})==4)
check('Definition has no observation clock','observed_at' not in d and d['configuration_kind']=='site_definition')
check('Installed definition equals exact Git example',d==json.loads((root/'site.example.json').read_text()))
check('Web can read root-owned immutable metadata',target.stat().st_uid==0 and target.stat().st_mode&0o022==0 and subprocess.run(['runuser','-u','phoenix-web','--','test','-r',str(target)],capture_output=True).returncode==0)
check('No false current inventory',inventory.get('available') is False and inventory.get('status')=='unavailable' and not inventory.get('guests'))
check('Unconfigured inventory still supplies the configured definition',inventory.get('network_topology')==d)
print(json.dumps({'passed':all(c['passed'] for c in checks),'checks':checks,'observed_at':time.time(),'definition_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'source_commit':pathlib.Path('/root/source-git-commit').read_text().strip(),'network_changes':False,'service_restarted':False}))
