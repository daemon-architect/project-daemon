import sys,json,pathlib
sys.path.insert(0,'r430-proxmox');from integrate import node,host,ROOT
keys={}
for name,fn in [('forge01',lambda c:host('forge',c)),('forge02',node)]:
 keys[name]=fn("import pathlib,json;print(json.dumps({'key':pathlib.Path('/root/.ssh/id_rsa.pub').read_text().strip()}))")['key']
keys['operator']=pathlib.Path('/home/operator/.ssh/daemon_ops_ed25519.pub').read_text().strip()
nft='''#!/usr/sbin/nft -f
flush ruleset
table inet witness {
 chain input {
  type filter hook input priority 0; policy drop;
  iifname "lo" accept
  ct state established,related accept
  ct state invalid drop
  ip saddr 192.168.80.0/24 ip protocol icmp accept
  ip saddr {192.168.80.10,192.168.80.14,192.168.80.100,192.168.80.23} tcp dport 22 accept
  ip saddr {192.168.80.10,192.168.80.14} tcp dport 5403 accept
 }
 chain forward {type filter hook forward priority 0; policy drop;}
 chain output {type filter hook output priority 0; policy accept;}
}
'''
sshkeys=['restrict,from="192.168.80.10" '+keys['forge01'],'restrict,from="192.168.80.14" '+keys['forge02'],'restrict,from="192.168.80.100" '+keys['operator']]
cfg={'hostname':'quorum-01','fqdn':'quorum-01.daemon.home.arpa','manage_etc_hosts':True,'disable_root':False,'ssh_pwauth':False,'users':[{'name':'root','lock_passwd':True,'ssh_authorized_keys':sshkeys}],'package_update':True,'package_upgrade':True,'packages':['corosync-qnetd','nftables','qemu-guest-agent','unattended-upgrades'],'write_files':[{'path':'/etc/nftables.conf','permissions':'0600','content':nft},{'path':'/etc/ssh/sshd_config.d/10-daemon.conf','permissions':'0600','content':'PermitRootLogin prohibit-password\nPasswordAuthentication no\nKbdInteractiveAuthentication no\nAllowTcpForwarding no\nX11Forwarding no\n'},{'path':'/etc/apt/apt.conf.d/52daemon-security','permissions':'0644','content':'Unattended-Upgrade::Automatic-Reboot "false";\n'}],'runcmd':[['nft','-c','-f','/etc/nftables.conf'],['systemctl','enable','--now','nftables'],['systemctl','enable','--now','corosync-qnetd'],['systemctl','enable','--now','qemu-guest-agent'],['systemctl','restart','ssh']]}
network={'version':2,'ethernets':{'management':{'match':{'macaddress':'02:da:80:00:00:15'},'set-name':'mgmt0','addresses':['192.168.80.15/24'],'routes':[{'to':'default','via':'192.168.80.1'}],'nameservers':{'addresses':['192.168.80.1'],'search':['daemon.home.arpa']}}}}
r=node(r'''import pathlib,json,sys,subprocess,base64,os
v=json.load(sys.stdin);os.umask(0o077);p=pathlib.Path('/root/daemon-provisioning/witness-seed');p.mkdir(mode=0o700,exist_ok=True)
for name,content in v.items():(p/name).write_text(content)
iso=p/'seed.iso';subprocess.run(['genisoimage','-quiet','-output',str(iso),'-volid','cidata','-joliet','-rock','user-data','meta-data','network-config'],cwd=p,check=True,capture_output=True)
print(json.dumps({'seed':base64.b64encode(iso.read_bytes()).decode()}))''',{'user-data':'#cloud-config\n'+json.dumps(cfg),'meta-data':json.dumps({'instance-id':'daemon-quorum-01-v1','local-hostname':'quorum-01'}),'network-config':json.dumps(network)},timeout=40)
print(json.dumps(host('arrakis',r'''import sys,json,pathlib,base64
v=json.load(sys.stdin);p=pathlib.Path('/mnt/Datastore00/encrypted/quorum-witness/seed.iso');p.write_bytes(base64.b64decode(v['seed']));p.chmod(0o600);print(json.dumps({'public_key_only_seed_staged':True}))''',r)))
