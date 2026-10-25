import sys,json
sys.path.insert(0,'r430-proxmox');from integrate import node,host,ROOT
keys={}
for label,fn in [('forge01',lambda c:host('forge',c)),('forge02',node)]:keys[label]=fn("import pathlib,json;print(json.dumps({'root_public':pathlib.Path('/root/.ssh/id_rsa.pub').read_text().strip(),'host_public':pathlib.Path('/etc/ssh/ssh_host_ed25519_key.pub').read_text().strip()}))")
print(json.dumps(host('forge',r'''import pathlib,json,sys
v=json.load(sys.stdin);assert not pathlib.Path('/usr/local/sbin/daemon-host-observation').exists();assert not pathlib.Path('/usr/local/sbin/daemon-host-config-export').exists()
p=pathlib.Path('/root/.ssh/authorized_keys');s=p.read_text();key=v['root_public']
if key.split()[1] not in s:p.write_text(s.rstrip()+'\nfrom="192.168.80.14" '+key+'\n')
print(json.dumps({'source_restricted_join_key_added':True,'existing_forced_commands_unchanged':True}))''',keys['forge02'])))
for label,fn,peer,addr in [('forge01',lambda c,d:host('forge',c,d),'forge02','192.168.80.14'),('forge02',node,'forge01','192.168.80.10')]:
 r=fn(r'''import pathlib,json,sys,subprocess
v=json.load(sys.stdin);p=pathlib.Path('/root/.ssh/known_hosts');p.parent.mkdir(mode=0o700,exist_ok=True);s=p.read_text() if p.exists() else ''
for address,key in [(v['address'],v['peer_key']),('192.168.80.15',v['witness_key'])]:
 k=key.split();line=address+' '+k[0]+' '+k[1]
 if line not in s:s=s.rstrip()+'\n'+line+'\n'
p.write_text(s);p.chmod(0o600)
r=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=5','root@192.168.80.15','systemctl is-active corosync-qnetd nftables'],capture_output=True,text=True,timeout=15);assert r.returncode==0,'Witness pinned authentication failed'
print(json.dumps({'witness_authenticated':True,'qnetd_and_firewall_active':r.stdout.strip().splitlines()==['active','active']}))''',{'address':addr,'peer_key':keys[peer]['host_public'],'witness_key':(ROOT/'witness-known-hosts').read_text().split(' ',1)[1]});print(json.dumps({label:r}))
