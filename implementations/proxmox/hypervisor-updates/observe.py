#!/usr/bin/python3
import json,pathlib,subprocess,time,re,socket

def observe():
 def command(args):return subprocess.check_output(args,text=True,stderr=subprocess.PIPE,timeout=20).strip()
 receipt_path=pathlib.Path('/var/lib/daemon/hypervisor-updates/current.json')
 receipt=json.loads(receipt_path.read_text()) if receipt_path.exists() else {'phase':'not_run'}
 receipt={k:receipt[k] for k in ('host','phase','started_at','completed_at','package_count','guests_unchanged','running_kernel','newest_installed_kernel','kernel_activation_pending','reboot_performed','error') if k in receipt}
 running=command(['uname','-r']);installed=command(['dpkg-query','-W','-f=${binary:Package} ${db:Status-Status}\n','proxmox-kernel-*'])
 kernels=[line.split()[0].removeprefix('proxmox-kernel-').removesuffix('-signed') for line in installed.splitlines() if re.fullmatch(r'proxmox-kernel-\d+\.\d+\.\d+-\d+-pve-signed installed',line)]
 latest=sorted(kernels,key=lambda s:[int(x) for x in re.findall(r'\d+',s)])[-1] if kernels else None
 return {'name':socket.gethostname(),'observed_at':time.time(),'available':True,'running_kernel':running,'newest_installed_kernel':latest,'kernel_activation_pending':running!=latest if latest else None,'receipt':receipt,'maintenance_hold':pathlib.Path('/etc/daemon/hypervisor-updates.pause').exists(),'platform_version':command(['dpkg-query','-W','-f=${Version}','pve-manager'])}
if __name__=='__main__':print(json.dumps(observe()))
