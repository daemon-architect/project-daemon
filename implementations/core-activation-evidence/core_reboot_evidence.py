"""Read-only core-member activation evidence; never executes the rollout script."""
import ast
import json
import pathlib
import time

PROBE = r'''import json,os,pathlib,time
now=time.time();running=os.uname().release
marker=pathlib.Path('/run/reboot-required').exists()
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
link=pathlib.Path('/vmlinuz')
selected=link.resolve().name.removeprefix('vmlinuz-') if link.is_symlink() else None
print(json.dumps({'observed_at':now,'running_kernel':running,
 'boot_at':now-float(pathlib.Path('/proc/uptime').read_text().split()[0]),
 'marker_present':marker,'required':True if marker else None,
 'available':marker,'method':'Distribution reboot-required marker',
 'activation_checks':{'processes_checked':checked,'processes_using_deleted_system_code':affected,
 'unreadable_processes':unreadable,'kernel_symlink_matches_running':selected==running if selected else None},
 'limitation':'An absent marker and no deleted mappings do not prove that every kernel or service update is active; kernel symlinks do not prove firmware boot selection.'}))'''


def targets(source):
    """Extract only the literal allowlist, without importing executable rollout code."""
    tree = ast.parse(source)
    values = [ast.literal_eval(node.value) for node in tree.body
              if isinstance(node, ast.Assign)
              and any(isinstance(t, ast.Name) and t.id == 'TARGETS' for t in node.targets)]
    if len(values) != 1:
        raise ValueError('Expected one core rollout target list')
    rows = values[0]
    if not isinstance(rows, list) or not rows or len(rows) > 20:
        raise ValueError('Invalid core rollout target list')
    names = set()
    for row in rows:
        if not isinstance(row, (tuple, list)) or len(row) != 2:
            raise ValueError('Invalid target')
        name, address = row
        if not isinstance(name, str) or not name.isalnum() or name in names:
            raise ValueError('Invalid target name')
        if address is not None and (not isinstance(address, str) or not address):
            raise ValueError('Invalid target address')
        names.add(name)
    return rows


def collect(remote, source_path='/usr/local/sbin/daemon-enterprise-update-cycle'):
    members = []
    receipts = {}
    for name, address in targets(pathlib.Path(source_path).read_text()):
        try:
            evidence = remote(address, PROBE, 20)
            phase = ('Reboot marker present; coordinate reboot' if evidence['marker_present']
                     else 'No reboot marker; full activation status not established')
            checks = evidence.get('activation_checks', {})
            if checks:
                phase += '; deleted system-code processes: ' + str(checks['processes_using_deleted_system_code'])
                if checks['unreadable_processes']:
                    phase += '; unreadable processes: ' + str(checks['unreadable_processes'])
                match = checks['kernel_symlink_matches_running']
                phase += '; kernel symlink: ' + ('matches' if match is True else 'differs' if match is False else 'not available')
            receipts['Current activation: ' + name.upper()] = {
                'state': phase, 'observed_at': evidence['observed_at'],
                'running_version': evidence['running_kernel']}
        except Exception:
            evidence = {'observed_at': time.time(), 'available': False, 'required': None,
                        'error': 'Current host evidence unavailable'}
            receipts['Current activation: ' + name.upper()] = {
                'state': 'Unavailable; do not infer healthy', 'observed_at': evidence['observed_at']}
        members.append(dict(name=name, **evidence))
    return {'members': members, 'receipts': receipts}
