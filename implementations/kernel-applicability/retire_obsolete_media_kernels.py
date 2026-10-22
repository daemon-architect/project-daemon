"""Retire two explicitly reviewed inactive kernels; preserve running/default and fallback."""
import pathlib,subprocess,json,time,shutil,re,os
CURRENT='6.12.0-211.66.1.el10_2.x86_64'
FALLBACK='6.12.0-211.65.1.el10_2.x86_64'
OLD={'6.12.0-211.62.1.el10_2.x86_64','6.12.0-211.64.1.el10_2.x86_64'}
NAMES={'kernel-core','kernel-modules','kernel-modules-core','kernel-modules-extra'}
def run():
 os.umask(0o077)
 def cmd(*a):return subprocess.check_output(a,text=True,stderr=subprocess.PIPE)
 def packages():return set(cmd('rpm','-qa','--qf','%{NAME} %{VERSION}-%{RELEASE}.%{ARCH}\n').splitlines())
 assert cmd('uname','-r').strip()==CURRENT
 default=cmd('grubby','--default-kernel').strip();assert default=='/boot/vmlinuz-'+CURRENT
 for version in [CURRENT,FALLBACK]:
  assert pathlib.Path('/boot/vmlinuz-'+version).is_file() and pathlib.Path('/boot/initramfs-'+version+'.img').stat().st_size>1024**2
  assert '/boot/vmlinuz-'+version in cmd('grubby','--info=ALL')
 before=packages();selected={s for s in before if s.split()[0] in NAMES and s.split()[1] in OLD};assert len(selected)==8
 units=[x.split()[0] for x in cmd('systemctl','list-units','--type=service','--state=active','--no-legend','--no-pager').splitlines() if re.search(r'plex|radarr|sonarr|seerr|sabnzbd|prowlarr|nginx|gluetun|qbittorrent|xteve|threadfin',x,re.I)]
 assert units,'No application-service baseline; refuse blind cleanup'
 states={u:cmd('systemctl','show',u,'-p','MainPID','-p','ActiveState').strip() for u in units}
 args=['dnf','--cacheonly','--setopt=clean_requirements_on_remove=False'];specs=[s.replace(' ','-',1) for s in sorted(selected)]
 plan=subprocess.run(args+['--assumeno','remove']+specs,capture_output=True,text=True,timeout=90)
 rows=re.findall(r'^\s+(kernel(?:-core|-modules|-modules-core|-modules-extra)?)\s+(x86_64)\s+(\S+)\s+@',plan.stdout,re.M)
 assert {n+' '+v+'.'+a for n,a,v in rows}==selected and re.search(r'Remove\s+8 Packages',plan.stdout),'Unexpected transaction scope'
 cp=pathlib.Path('/var/lib/daemon/security-hardening')/('kernel-retirement-'+str(time.time_ns()));cp.mkdir(parents=True,mode=0o700);(cp/'packages-before.json').write_text(json.dumps(sorted(before)));(cp/'grubby-before.txt').write_text(cmd('grubby','--info=ALL'));(cp/'plan.txt').write_text(plan.stdout+plan.stderr)
 free=shutil.disk_usage('/boot').free
 with (cp/'transaction.log').open('w') as f:p=subprocess.run(args+['-y','remove']+specs,stdout=f,stderr=subprocess.STDOUT,timeout=240)
 assert p.returncode==0,'Package transaction failed; inspect protected log'
 after=packages();assert before-after==selected and not after-before
 assert cmd('uname','-r').strip()==CURRENT and cmd('grubby','--default-kernel').strip()==default
 assert pathlib.Path('/boot/initramfs-'+FALLBACK+'.img').exists() and '/boot/vmlinuz-'+FALLBACK in cmd('grubby','--info=ALL')
 assert all(cmd('systemctl','show',u,'-p','MainPID','-p','ActiveState').strip()==s for u,s in states.items()),'Application state changed during cleanup'
 r={'observed_at':time.time(),'removed_kernel_versions':sorted(OLD),'removed_packages':len(selected),'retained_running_kernel':CURRENT,'retained_fallback':FALLBACK,'boot_free_before_gib':round(free/1024**3,3),'boot_free_after_gib':round(shutil.disk_usage('/boot').free/1024**3,3),'application_services_unchanged':True,'application_service_count':len(units),'reboot_performed':False,'checkpoint':str(cp)};(cp/'receipt.json').write_text(json.dumps(r,indent=2));return r
if __name__=='__main__':print(json.dumps(run()))
