"""Read-only Debian/Proxmox kernel and runtime activation evidence."""
import json,os,pathlib,re,subprocess,time

def kernel_release(package):
    name=package.split(':',1)[0]
    if name.startswith('linux-image-') and not name.endswith(('-dbg','-dbgsym')):
        release=name.removeprefix('linux-image-')
    elif name.startswith('proxmox-kernel-') and name.endswith('-pve-signed'):
        release=name.removeprefix('proxmox-kernel-').removesuffix('-signed')
    else:return None
    return release if re.fullmatch(r'\d+\.\d+\.\d+[A-Za-z0-9.+~_-]*',release) else None

def evaluate_kernel(packages,running,present,compare,marker=False):
    rows=[]
    for package,version,status in packages:
        release=kernel_release(package)
        if status=='installed' and release:rows.append((release,version))
    if not rows:return {'available':False,'required':True if marker else None,'error':'Installed kernel inventory is unavailable'}
    missing=sorted({release for release,version in rows if not present(release)})
    if missing:return {'available':False,'required':True if marker else None,'error':'An installed kernel image or module directory is missing','missing_kernel_count':len(missing)}
    best=[];best_version=None
    for release,version in rows:
        order=1 if best_version is None else compare(version,best_version)
        if order>0:best=[release];best_version=version
        elif order==0:best.append(release)
    best=sorted(set(best));selected=running if running in best else best[-1]
    return {'available':True,'required':bool(marker or running not in best),
            'newest_installed_kernel':selected,'installed_kernel_count':len(set(r for r,v in rows)),
            'running_kernel_is_newest_installed':running in best}

def compare_versions(a,b):
    for op,result in [('gt',1),('lt',-1),('eq',0)]:
        p=subprocess.run(['dpkg','--compare-versions',a,op,b],capture_output=True,timeout=3)
        if p.returncode==0:return result
        if p.returncode!=1:raise RuntimeError('Kernel version comparison failed')
    raise RuntimeError('Kernel version ordering is unavailable')

def collect():
    now=time.time();running=os.uname().release;marker=pathlib.Path('/run/reboot-required').exists()
    out={'observed_at':now,'running_kernel':running,'boot_at':now-float(pathlib.Path('/proc/uptime').read_text().split()[0]),'marker_present':marker,
         'method':'Installed kernel images/modules and distribution reboot marker; runtime mappings reported separately',
         'limitation':'This verifies current kernel/marker activation, not firmware boot selection or every application update. No restart or reboot is performed.'}
    try:
        p=subprocess.run(['dpkg-query','-W','-f=${binary:Package}\t${Version}\t${db:Status-Status}\n'],capture_output=True,text=True,timeout=8)
        if p.returncode:raise RuntimeError('Package inventory unavailable')
        rows=[tuple(line.split('\t')) for line in p.stdout.splitlines() if len(line.split('\t'))==3]
        present=lambda release:(pathlib.Path('/boot')/('vmlinuz-'+release)).is_file() and (pathlib.Path('/lib/modules')/release).is_dir()
        out.update(evaluate_kernel(rows,running,present,compare_versions,marker))
    except Exception as error:
        out.update(available=False,required=True if marker else None,error='Kernel inventory check unavailable: '+type(error).__name__)
    checked=0;affected=0;unreadable=0
    for proc in pathlib.Path('/proc').iterdir():
        if not proc.name.isdigit():continue
        try:
            maps=(proc/'maps').read_text();exe=os.readlink(proc/'exe')
            stale=any(line.endswith(' (deleted)') and any(prefix in line for prefix in ['/usr/lib/','/lib/','/usr/bin/','/usr/sbin/']) for line in maps.splitlines())
            stale=stale or (exe.endswith(' (deleted)') and exe.startswith(('/usr/','/bin/','/sbin/')))
            affected+=int(stale);checked+=1
        except (FileNotFoundError,ProcessLookupError):pass
        except PermissionError:unreadable+=1
    link=pathlib.Path('/vmlinuz');selected=link.resolve().name.removeprefix('vmlinuz-') if link.is_symlink() else None
    out['activation_checks']={'processes_checked':checked,'processes_using_deleted_system_code':affected,'unreadable_processes':unreadable,'kernel_symlink_matches_running':selected==running if selected else None}
    return out
if __name__=='__main__':print(json.dumps(collect()))
