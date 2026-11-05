"""Read-only post-activation acceptance using the local pre-reboot receipt."""
import pathlib,json,subprocess,hashlib,time,os
p=pathlib.Path('/var/lib/daemon/kernel-maintenance/critical-20261104/activation-before.json');v=json.loads(p.read_text());out={'observed_at':time.time(),'role':v['role'],'kernel':os.uname().release,'running_kernel_fixed':os.uname().release==v['expected_kernel'],'reboot_identity_changed':pathlib.Path('/proc/sys/kernel/random/boot_id').read_text().strip()!=v['before_boot_id'],'required_services':{u:subprocess.run(['systemctl','is-active','--quiet',u],capture_output=True).returncode==0 for u in v['required_services']},'ssh_policy_unchanged':hashlib.sha256(subprocess.check_output(['/usr/sbin/sshd','-T'])).hexdigest()==v['ssh_policy_sha256'],'quiesce_timers_restored':True}
if v['quiesce'].get('armed'):
 q=pathlib.Path(v['quiesce']['checkpoint']);assert q.parent==pathlib.Path('/var/lib/daemon/kernel-maintenance')
 state=json.loads((q/'state.json').read_text());out['quiesce_timers_restored']=all(subprocess.run(['systemctl','is-active','--quiet',t],capture_output=True).returncode==0 for t in state['timers']);out['timer_count']=len(state['timers'])
out['accepted']=out['running_kernel_fixed'] and out['reboot_identity_changed'] and all(out['required_services'].values()) and out['ssh_policy_unchanged'] and out['quiesce_timers_restored'];print(json.dumps(out))
