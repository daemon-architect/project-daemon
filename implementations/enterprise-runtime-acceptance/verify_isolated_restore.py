"""Read-only isolation gate for an explicitly named disposable recovery VM."""
import argparse,json,re,subprocess
PRODUCTION={100,501,521,522,523,525,529,531,532,540,541}
def validate(config,vmid,storage,name):
 assert 900<=vmid<=999 and vmid not in PRODUCTION,'Disposable VMID range required'
 assert name.startswith('RECOVERY-TEST-') and config.get('name')==name,'Unexpected guest identity'
 assert config.get('onboot',0)==0,'Restore must not start automatically'
 assert not config.get('lock'),'Concurrent operation present'
 assert not any(re.fullmatch(r'(net|hostpci|usb|virtiofs|unused)\d+',k) or k in ['hookscript','args','unused0','ivshmem','cicustom'] for k in config),'External device, script or shared mapping present'
 assert all(v=='socket' for k,v in config.items() if re.fullmatch(r'serial\d+',k)),'Host serial passthrough present'
 disks=[]
 for key,value in config.items():
  if not re.fullmatch(r'(scsi|sata|virtio|ide|efidisk|tpmstate)\d+',key):continue
  volume=value.split(',')[0]
  if volume == 'none':continue
  assert volume.startswith(storage+':'),'Unexpected storage'
  assert re.fullmatch(re.escape(storage)+r':(?:'+str(vmid)+r'/)?vm-'+str(vmid)+r'-disk-\d+(?:\.(?:raw|qcow2))?',volume),'Volume does not belong to disposable guest'
  disks.append(key)
 assert disks,'No restored disks found'
 return {'isolation_verified':True,'network_interfaces':0,'external_devices':0,'disk_count':len(disks)}
def main():
 p=argparse.ArgumentParser();p.add_argument('--vmid',type=int,required=True);p.add_argument('--storage',required=True);p.add_argument('--name',required=True);a=p.parse_args()
 assert 900<=a.vmid<=999 and a.vmid not in PRODUCTION
 r=subprocess.run(['pvesh','get','/nodes/forge-01/qemu/'+str(a.vmid)+'/config','--output-format','json'],capture_output=True,text=True,timeout=20);assert r.returncode==0
 result=validate(json.loads(r.stdout),a.vmid,a.storage,a.name)
 result['guest_started_by_verifier']=False;result['scope']='Configuration isolation only; not boot, service, data-integrity or full-environment restore acceptance'
 print(json.dumps(result))
if __name__=='__main__':main()
