"""Read-only core-member activation evidence; never executes the rollout script."""
import ast
import json
import pathlib
import time

PROBE = pathlib.Path(__file__).with_name('core_activation_probe.py').read_text()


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
            phase = ('Kernel or reboot marker needs coordinated activation' if evidence.get('required') is True
                     else 'No reboot required by current kernel and marker checks' if evidence.get('available') and evidence.get('required') is False
                     else 'Current kernel activation evidence is unavailable')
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
