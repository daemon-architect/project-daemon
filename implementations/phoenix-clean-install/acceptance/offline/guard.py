#!/usr/bin/python3
"""Expire only the exact owned clean-install acceptance guest; no forced stop."""
import json,pathlib,subprocess,time,re,shutil,os
ROOT=pathlib.Path('/var/lib/daemon/phoenix-clean-acceptance')
def main():
 p=ROOT/'lease.json'
 if not p.exists():return
 lease=json.loads(p.read_text())
 if lease.get('cleanup')=='temporary_vm_removed' or time.time()<lease['deadline']:return
 def run(a,timeout=20):return subprocess.check_output(a,text=True,stderr=subprocess.PIPE,timeout=timeout)
 vmid=str(lease['vmid']);assert vmid=='9911' and re.fullmatch(r'[0-9a-f]{32}',lease['run_id']);base='/nodes/forge-01/qemu/'+vmid
 resources=json.loads(run(['pvesh','get','/cluster/resources','--output-format','json']))
 if any(x.get('vmid')==int(vmid) for x in resources):
  cfg=json.loads(run(['pvesh','get',base+'/config','--output-format','json']));assert cfg.get('name')=='PHOENIX-CLEAN-VERIFY' and cfg.get('description')=='phoenix-clean-acceptance:'+lease['run_id'];assert not int(cfg.get('onboot',0))
  for key,value in cfg.items():
   if re.fullmatch(r'(?:scsi|virtio|sata|ide|efidisk|tpmstate|unused)\d+',key):
    volume=value.split(',',1)[0]
    if 'media=cdrom' in value:assert volume in ['none','local:iso/phoenix-clean-'+lease['run_id']+'.iso']
    else:assert volume.startswith('local-lvm:vm-9911-')
  state=json.loads(run(['pvesh','get',base+'/status/current','--output-format','json']))
  if state['status']!='stopped':run(['qm','shutdown',vmid,'--timeout','90'],100)
  state=json.loads(run(['pvesh','get',base+'/status/current','--output-format','json']));assert state['status']=='stopped';run(['qm','destroy',vmid,'--purge','1'],90)
 seed=ROOT/'seed'
 if seed.exists():
  assert not seed.is_symlink() and not os.path.ismount(seed);metadata=json.loads((seed/'meta-data').read_text());assert metadata['instance-id']=='phoenix-clean-'+lease['run_id'];shutil.rmtree(seed)
 for artifact in [ROOT/'seed.iso',pathlib.Path('/var/lib/vz/template/iso')/('phoenix-clean-'+lease['run_id']+'.iso')]:
  if artifact.exists():assert not artifact.is_symlink() and artifact.stat().st_uid==0;artifact.unlink()
 lease.update(cleanup='temporary_vm_removed',seed_material_removed=True,cleaned_at=time.time());tmp=p.with_suffix('.pending');tmp.write_text(json.dumps(lease));tmp.chmod(0o600);tmp.replace(p)
if __name__=='__main__':main()
