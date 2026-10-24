"""Read-only evidence of replaced security-library mappings; never read process arguments."""
import json, os, pathlib, re, time
LIBRARIES=('libbrotlidec.so','libunbound.so')

def classify_maps(text):
    return sorted({name for name in LIBRARIES for row in text.splitlines()
                   if name in row and row.rstrip().endswith('(deleted)')})

def collect(proc='/proc'):
    assert os.geteuid()==0,'Complete process-map observation requires root'
    now=time.time();pending={};denied=0;observed=0;vanished=0
    for p in pathlib.Path(proc).iterdir():
        if not p.name.isdigit():continue
        try:
            maps=(p/'maps').read_text();observed+=1
            replaced=classify_maps(maps)
            if not replaced:continue
            command=(p/'comm').read_text().strip()
            units=sorted({part for row in (p/'cgroup').read_text().splitlines() for part in row.split('/')
                          if re.fullmatch(r'[A-Za-z0-9_.@:-]+\.service',part)})
            # No command lines, environment, mapped paths, network peers or guest/media names.
            kind='virtual-machine-process' if command in ('kvm','qemu-system-x86') or command.startswith('qemu-system') else 'service' if units else 'other-process'
            identity=tuple(units) if units else (kind,)
            row=pending.setdefault(identity,{'kind':kind,'units':units,'process_count':0,'libraries':set()})
            row['process_count']+=1;row['libraries'].update(replaced)
        except (FileNotFoundError,ProcessLookupError):vanished+=1
        except PermissionError:denied+=1
    groups=[{**row,'libraries':sorted(row['libraries'])} for row in pending.values()]
    return {'observed_at':now,'state':'incomplete' if denied else 'activation_required' if groups else 'no_replaced_target_libraries',
            'scope':'Deleted mappings of Brotli decoder and Unbound shared libraries only; not a complete runtime vulnerability assessment',
            'observed_processes':observed,'processes_vanished':vanished,'access_denied':denied,
            'affected_processes':sum(x['process_count'] for x in groups),'groups':groups}

if __name__=='__main__':print(json.dumps(collect()))
