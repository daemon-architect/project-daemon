import sys,json
sys.path.insert(0,'r430-proxmox');from integrate import host,ROOT
r=host('arrakis',r'''import subprocess,json,pathlib
p='/mnt/Datastore00/encrypted/quorum-witness/'
def call(method,*args):
 r=subprocess.run(['midclt','call',method]+[json.dumps(a) for a in args],capture_output=True,text=True,timeout=70)
 if r.returncode:raise RuntimeError(method+' failed: '+r.stderr[:500])
 try:return json.loads(r.stdout)
 except Exception:return r.stdout.strip()
items=call('vm.query',[["name","=","QUORUM01"]]);assert not items,'Witness already exists; inspect before rerunning'
v=call('vm.create',{'name':'QUORUM01','description':'Enterprise Forge quorum witness on independent Arrakis hardware. Key-only administration; no user workloads. Bootstrap pending acceptance.','memory':1024,'vcpus':1,'cores':1,'threads':1,'cpu_mode':'HOST-MODEL','bootloader':'UEFI','autostart':False,'ensure_display_device':False,'time':'UTC','shutdown_timeout':90})
id=v['id'];receipt={'vm_id':id,'created':True,'started':False};pathlib.Path('/root/daemon-quorum-provisioning.json').write_text(json.dumps(receipt))
for order,attrs in [(100,{'dtype':'RAW','path':p+'quorum-01.raw','type':'VIRTIO','exists':True,'boot':True}),(200,{'dtype':'CDROM','path':p+'seed.iso'}),(300,{'dtype':'NIC','type':'VIRTIO','nic_attach':'vlan80','mac':'02:da:80:00:00:15'})]:call('vm.device.create',{'vm':id,'attributes':attrs,'order':order})
call('vm.start',id);receipt.update(started=True,status=call('vm.status',id));pathlib.Path('/root/daemon-quorum-provisioning.json').write_text(json.dumps(receipt));print(json.dumps(receipt))''',timeout=240)
(ROOT/'witness-vm-verification.json').write_text(json.dumps(r,indent=2));print(json.dumps(r))
