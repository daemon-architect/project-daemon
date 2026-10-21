import pathlib,subprocess,json,time,os
os.umask(0o077);R=pathlib.Path('/var/lib/daemon/controller-replacement');VM='543';state=json.loads((R/'current.json').read_text())
def save():(R/'current.json').write_text(json.dumps(state,indent=2))
def run(a,timeout=120,input=None):
 p=subprocess.run(a,input=input,capture_output=True,text=True,timeout=timeout)
 if p.returncode:
  (R/'conversion-error.log').write_text(p.stderr+p.stdout);raise RuntimeError('Failed '+a[0]+'; inspect protected conversion log')
 return p.stdout
try:
 assert state['state']=='offline_restore_ready';assert 'stopped' in run(['qm','status',VM])
 cfg=json.loads(run(['pvesh','get','/nodes/forge-01/qemu/'+VM+'/config','--output-format','json']));assert cfg['name']=='DAEMON-CTRL-STAGE' and not any(k.startswith('net') for k in cfg)
 src=run(['pvesm','path',state['source_volume']]).strip();dst=run(['pvesm','path',state['target_volume']]).strip();assert src!=dst
 state['state']='building_lvm_layout';save()
 commands=f'''add-drive-opts {src} readonly:true format:raw
add-drive-opts {dst} format:raw
run
part-init /dev/sdb gpt
part-add /dev/sdb p 2048 2099199
part-set-gpt-type /dev/sdb 1 C12A7328-F81F-11D2-BA4B-00A0C93EC93B
part-add /dev/sdb p 2099200 -2048
part-set-gpt-type /dev/sdb 2 E6D6D379-F507-44C2-A23C-238F2A3DF928
pvcreate /dev/sdb2
vgcreate ctrlvg /dev/sdb2
lvcreate root ctrlvg 57344
copy-device-to-device /dev/sda2 /dev/ctrlvg/root sparse:true
e2fsck-f /dev/ctrlvg/root
resize2fs /dev/ctrlvg/root
copy-device-to-device /dev/sda1 /dev/sdb1 sparse:true
sync
'''
 run(['guestfish'],1800,commands)
 state['state']='preparing_isolated_guest';save()
 # virt-customize operates only on the new stopped disk, in its separate appliance.
 run(['virt-customize','--add',dst,'--upload',str(R/'prepare_guest.py')+':/var/tmp/daemon-prepare-controller.py','--run-command','python3 /var/tmp/daemon-prepare-controller.py'],600)
 state['state']='installing_boot_support';save()
 run(['virt-customize','--add',dst,'--install','lvm2','--run-command','update-initramfs -u -k all','--run-command','grub-install --target=x86_64-efi --efi-directory=/boot/efi --bootloader-id=debian --no-nvram --removable','--run-command','update-grub'],1800)
 run(['qm','set',VM,'--boot','order=scsi1','--delete','scsi0'])
 state.update(state='isolated_boot_ready',root_lv_gib=56,disk_gib=64,swap_file_gib=2,old_disk_retained=True,automation_masked=True,network_interfaces=0,finished_at=time.time());save()
except Exception as e:state.update(state='failed',reason=str(e)[:180]);save();raise
