#!/usr/bin/python3
"""Site-dependent, stopped-guest bootstrap recovery; see README stop conditions."""
import subprocess,json,pathlib,sys,time,shutil,re,os,hashlib
v=json.load(sys.stdin)
def cmd(a,timeout=35):return subprocess.run(a,capture_output=True,text=True,timeout=timeout,check=True).stdout
cfg=json.loads(cmd(['pvesh','get','/nodes/forge-02/qemu/550/config','--output-format','json']));assert cfg['name']=='DAEMON-LLM-01' and cfg['boot']=='order=scsi0'
assert subprocess.run(['qm','agent','550','ping'],capture_output=True,timeout=10).returncode!=0,'Guest agent ready; use native maintenance instead'
site=json.loads(pathlib.Path('/var/lib/daemon/local-llm/site.json').read_text());mac=re.search(r'(?:^|,)virtio=([a-fA-F0-9:]+)',cfg['net0']).group(1).lower();assert mac==site['mac'].lower()
assert isinstance(site['address'],str) and isinstance(site['gateway'],str)
compile(v['worker'],'repair_base_guest.py','exec')
root=pathlib.Path('/var/lib/daemon/local-llm/offline-repair');root.mkdir(mode=0o700,exist_ok=True);loop=None;mounted=False;stopped=False
cp=pathlib.Path('/var/backups/daemon/llm-base-'+str(time.time_ns()));cp.mkdir(parents=True,mode=0o700)
try:
 cmd(['qm','shutdown','550','--timeout','40'],45);assert 'stopped' in cmd(['qm','status','550']);stopped=True
 snap='base-repair-'+str(int(time.time()));cmd(['qm','snapshot','550',snap,'--description','Before guarded bootstrap network/account/readiness repair'],60)
 device=cmd(['pvesm','path',cfg['scsi0'].split(',')[0]]).strip();table=json.loads(cmd(['sfdisk','--json',device]))['partitiontable'];assert table['sectorsize']==512
 parts=[p for p in table['partitions'] if p['type'].upper()=='0FC63DAF-8483-4772-8E79-3D69D8477DE4'];assert len(parts)==1,'Unreviewed guest partition layout';part=parts[0]
 loop=cmd(['losetup','--read-only','--offset',str(part['start']*512),'--sizelimit',str(part['size']*512),'--find','--show',device]).strip()
 assert cmd(['blkid','-p','-s','TYPE','-o','value',loop]).strip()=='ext4';cmd(['losetup','--detach',loop]);loop=None
 loop=cmd(['losetup','--offset',str(part['start']*512),'--sizelimit',str(part['size']*512),'--find','--show',device]).strip()
 cmd(['mount','-t','ext4','-o','rw,nosuid,nodev,noexec',loop,str(root)]);mounted=True
 assert (root/'etc/hostname').read_text().strip()=='daemon-llm-01'
 assert not list((root/'etc/netplan').glob('*.yaml')),'Unexpected existing network configuration'
 net={'network':{'version':2,'renderer':'networkd','ethernets':{'eth0':{'match':{'macaddress':mac},'set-name':'eth0','dhcp4':False,'addresses':[site['address']+'/24'],'routes':[{'to':'default','via':site['gateway']}],'nameservers':{'addresses':[site['gateway']]}}}}}
 unit='[Unit]\nDescription=Guarded initial base repair for the dedicated inference guest\nAfter=network-online.target\nWants=network-online.target\nStartLimitIntervalSec=3600\nStartLimitBurst=3\n[Service]\nType=oneshot\nExecStart=/usr/bin/python3 /var/lib/daemon/local-llm/repair_base_guest.py\nTimeoutStartSec=1000\nRestart=on-failure\nRestartSec=120\nUMask=0077\nNice=10\nNoNewPrivileges=true\nPrivateTmp=true\n[Install]\nWantedBy=multi-user.target\n'
 files={'etc/netplan/60-daemon-static.yaml':json.dumps(net,indent=2)+'\n','etc/cloud/cloud.cfg.d/99-daemon-managed-network.cfg':'network: {config: disabled}\n','var/lib/daemon/local-llm/repair_base_guest.py':v['worker'],'var/lib/daemon/local-llm/base-repair-policy.json':json.dumps({'operator_public_key':site['operator_public_key']}),'etc/systemd/system/daemon-llm-base-repair.service':unit}
 manifest=[]
 for name,text in files.items():
  p=root/name;assert not p.exists(),'Existing repair file; concurrent repair blocked';p.parent.mkdir(parents=True,exist_ok=True)
  manifest.append({'path':name,'existed':False,'new_sha256':hashlib.sha256(text.encode()).hexdigest()});p.write_text(text);p.chmod(0o600 if 'policy' in name or 'netplan' in name else 0o644)
 marker=root/'var/lib/daemon/local-llm/base-ready'
 if marker.exists():assert marker.stat().st_size==0;shutil.copy2(marker,cp/'base-ready');marker.unlink()
 wants=root/'etc/systemd/system/multi-user.target.wants/daemon-llm-base-repair.service';assert not wants.exists();wants.symlink_to('../daemon-llm-base-repair.service')
 (cp/'manifest.json').write_text(json.dumps({'files':manifest,'snapshot':snap,'symlink':'etc/systemd/system/multi-user.target.wants/daemon-llm-base-repair.service'}));(cp/'manifest.json').chmod(0o600)
finally:
 if mounted:cmd(['umount',str(root)])
 if loop:cmd(['losetup','--detach',loop])
 if stopped:cmd(['qm','start','550'])
print(json.dumps({'vmid':550,'checkpoint':str(cp),'snapshot':snap,'files_installed':len(files),'network_match_normalized':True,'false_ready_marker_removed':True,'bounded_base_repair_enabled':True,'other_guests_changed':False,'host_network_changed':False,'models_or_inference_apps_installed':False}))