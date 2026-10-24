"""Read-only package candidates, native gates, runtime consumers and service health."""
import json, pathlib, re, subprocess, time

def command(args, timeout=40):
    return subprocess.run(args, capture_output=True, text=True, timeout=timeout)

def active(name):
    return command(['systemctl','is-active','--quiet',name]).returncode == 0


def inspect(names):
    import apt
    cache = apt.Cache()
    packages = {}
    for name in names:
        p = cache[name]
        packages[name] = {'installed':p.installed.version if p.installed else None,
                          'candidate':p.candidate.version if p.candidate else None,
                          'origins':[{'origin':o.origin,'label':o.label,'archive':o.archive,'trusted':o.trusted}
                                     for o in p.candidate.origins] if p.candidate else [],
                          'reverse_dependencies':command(['apt-cache','rdepends','--installed',name]).stdout.splitlines()[2:]}
    simulation = command(['apt-get','--simulate','--no-remove','--only-upgrade','install',*names],70)
    plan = [x for x in simulation.stdout.splitlines() if x.startswith(('Inst ','Remv ','Conf '))]
    consumers = {}
    for proc in pathlib.Path('/proc').iterdir():
        if not proc.name.isdigit(): continue
        try:
            matches = sorted({n for n in names if any(x in (proc/'maps').read_text() for x in
                                      ({'libbrotli1':['libbrotli'],'libunbound8':['libunbound']}[n]))})
            if not matches: continue
            groups = (proc/'cgroup').read_text().splitlines()
            units = sorted({part for row in groups for part in row.split('/')
                            if part.endswith('.service') and re.fullmatch(r'[A-Za-z0-9_.@:-]+\.service',part)})
            comm = (proc/'comm').read_text().strip()
            consumers[proc.name] = {'command':comm,'units':units,'libraries':matches}
        except (OSError,ProcessLookupError): pass
    lists = [p.stat().st_mtime for p in pathlib.Path('/var/lib/apt/lists').iterdir() if p.is_file()]
    running = command(['systemctl','list-units','--type=service','--state=running','--no-legend','--plain','--no-pager']).stdout
    services = [line.split()[0] for line in running.splitlines() if line.strip()]
    owner = pathlib.Path('/usr/local/sbin/daemon-scheduled-security-updates')
    return {'observed_at':time.time(),'packages':packages,'simulation_exit':simulation.returncode,'plan':plan,
            'held_packages':command(['apt-mark','showhold']).stdout.splitlines(),'dpkg_audit_clean':not command(['dpkg','--audit']).stdout.strip(),
            'list_age_seconds':time.time()-max(lists) if lists else None,'runtime_consumers':consumers,
            'running_services':services,'boot_id':pathlib.Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
            'native_permit_exists':pathlib.Path('/usr/local/sbin/daemon-update-permit').exists(),
            'native_permit_passed':command(['/usr/local/sbin/daemon-update-permit']).returncode==0 if pathlib.Path('/usr/local/sbin/daemon-update-permit').exists() else None,
            'maintenance_marker':pathlib.Path('/etc/daemon/update-maintenance').exists(),
            'host_update_owner_exists':owner.exists(),
            'core_cycle_active':active('daemon-enterprise-update-cycle.service'),
            'host_cycle_active':active('daemon-enterprise-security-update.service')}

if __name__ == '__main__':
    import sys
    print(json.dumps(inspect(json.load(sys.stdin)['names'])))
