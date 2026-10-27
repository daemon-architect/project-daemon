"""Runs on Forge-02. Creates only the dedicated, previously absent LLM VM."""
import hashlib,json,pathlib,subprocess,time,urllib.request,os
ROOT=pathlib.Path('/var/lib/daemon/local-llm'); ROOT.mkdir(parents=True,exist_ok=True,mode=0o700)
VMID='550'
def run(args,timeout=120):
 p=subprocess.run(args,capture_output=True,text=True,timeout=timeout)
 if p.returncode:raise RuntimeError('Command failed: '+args[0]+' '+args[1])
 return p.stdout.strip()
def get(path):return json.loads(run(['pvesh','get',path,'--output-format','json']))
def state(stage,**extra):
 p=ROOT/'build-state.json';p.write_text(json.dumps({'stage':stage,'observed_at':time.time(),**extra}));p.chmod(0o600)
def download(url,target):
 with urllib.request.urlopen(url,timeout=90) as src,target.open('wb') as dst:
  while b:=src.read(4*1024*1024):dst.write(b)
try:
 state('preflight')
 assert os.uname().nodename=='forge-02'
 assert not any(str(g.get('vmid'))==VMID for g in get('/cluster/resources')),'VMID occupied'
 assert 'Quorate:          Yes' in run(['pvecm','status'])
 n=get('/nodes/forge-02/status');assert n['memory']['free']>80*1024**3
 assert get('/nodes/forge-02/storage/local-lvm/status')['avail']>300*1024**3
 cfg=json.loads((ROOT/'site.json').read_text())
 base='https://cloud-images.ubuntu.com/noble/current/'
 filename='noble-server-cloudimg-amd64.img'
 state('downloading-os')
 download(base+'SHA256SUMS',ROOT/'SHA256SUMS');download(base+filename,ROOT/filename)
 expected=next(l.split()[0] for l in (ROOT/'SHA256SUMS').read_text().splitlines() if l.split()[-1].lstrip('*')==filename)
 h=hashlib.sha256()
 with (ROOT/filename).open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 assert h.hexdigest()==expected,'Image checksum mismatch'
 assert cfg.get('image_sha256')==expected,'Reviewed image digest differs; stop for image review'
 (ROOT/'source.json').write_text(json.dumps({'url':base+filename,'sha256':expected,'verification':'HTTPS publisher checksum; detached signature not verified'}))
 seed=ROOT/'seed';seed.mkdir(exist_ok=True)
 (seed/'meta-data').write_text('instance-id: daemon-llm-01-550\nlocal-hostname: daemon-llm-01\n')
 # No guest password or reusable private credential in cloud-init.
 user={'hostname':'daemon-llm-01','fqdn':'daemon-llm-01.daemon.home.arpa','manage_etc_hosts':True,'users':[{'name':'operator','primary_group':'users','groups':['sudo'],'sudo':'ALL=(ALL) NOPASSWD:ALL','shell':'/bin/bash','lock_passwd':True,'ssh_authorized_keys':[cfg['operator_public_key']]}], 'ssh_pwauth':False,'disable_root':True,'package_update':True,'packages':['qemu-guest-agent','docker.io','nginx','curl','zstd','python3','nftables'],'runcmd':[['bash','-c','set -euo pipefail; systemctl enable --now qemu-guest-agent docker; systemctl disable --now nginx; systemctl is-active --quiet qemu-guest-agent docker ssh; install -d -m 700 /var/lib/daemon/local-llm; touch /var/lib/daemon/local-llm/base-ready']]}
 (seed/'user-data').write_text('#cloud-config\n'+json.dumps(user))
 net={'version':2,'ethernets':{'eth0':{'match':{'macaddress':cfg['mac'].lower()},'set-name':'eth0','dhcp4':False,'addresses':[cfg['address']+'/24'],'routes':[{'to':'default','via':cfg['gateway']}],'nameservers':{'addresses':[cfg['gateway']]}}}}
 (seed/'network-config').write_text(json.dumps(net))
 run(['genisoimage','-output',str(ROOT/'seed.iso'),'-volid','cidata','-joliet','-rock',str(seed/'user-data'),str(seed/'meta-data'),str(seed/'network-config')])
 # ISO content belongs on the existing ISO-capable local store, not the thin pool.
 iso=pathlib.Path('/var/lib/vz/template/iso/daemon-llm-550-seed.iso');iso.parent.mkdir(parents=True,exist_ok=True);__import__('shutil').copy2(ROOT/'seed.iso',iso)
 state('creating-vm')
 run(['qm','create',VMID,'--name','DAEMON-LLM-01','--memory','65536','--cores','8','--sockets','2','--numa','1','--balloon','0','--cpu','host','--ostype','l26','--scsihw','virtio-scsi-single','--agent','enabled=1','--onboot','0','--startup','order=60,up=30,down=120','--net0','virtio='+cfg['mac']+',bridge=vmbr0,tag=80,firewall=1','--serial0','socket','--tags','infrastructure;local-ai;cpu-inference','--description','Dedicated local LLM; 16 vCPU, 64 GiB RAM, CPU inference. Deployment acceptance pending.'])
 run(['qm','importdisk',VMID,str(ROOT/filename),'local-lvm','--format','raw'],timeout=600)
 c=get('/nodes/forge-02/qemu/550/config');unused=[k for k in c if k.startswith('unused')];assert len(unused)==1
 run(['qm','set',VMID,'--scsi0',c[unused[0]]+',discard=on,iothread=1','--boot','order=scsi0','--ide2','local:iso/'+iso.name+',media=cdrom'])
 run(['qm','resize',VMID,'scsi0','200G'])
 run(['qm','start',VMID]);state('guest-booting',vmid=550,image_sha256=expected)
except Exception as e:
 state('failed',category=type(e).__name__,reason=str(e) if isinstance(e,(AssertionError,RuntimeError)) else 'See protected host journal');raise SystemExit(1)
