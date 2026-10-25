"""Run on Phoenix controller as root. Does not restart application services."""
import json
import pathlib
import runpy
import subprocess
import sys
import time
from patch import patch
p = pathlib.Path('/opt/daemon/phoenix/api/infrastructure_inventory.py')
old = p.read_text()
new = patch(old)
checkpoint = pathlib.Path('/opt/daemon/phoenix/checkpoints') / ('node-inventory-' + str(time.time_ns()))
checkpoint.mkdir(mode=0o700)
(checkpoint / 'original.py').write_text(old)
candidate = checkpoint / 'candidate.py'
candidate.write_text(new)
sys.path.insert(0, str(p.parent))
before = json.loads(pathlib.Path('/opt/daemon/state/phoenix/inventory-current.json').read_text())
after = runpy.run_path(str(candidate), run_name='inventory_validation')['collect']()
identity = lambda x: sorted((g['vmid'], g.get('node'), g.get('type')) for g in x['guests'])
assert identity(before) == identity(after), 'Guest identity changed; stop'
previous = {g['vmid']: g for g in before['guests']}
current = {g['vmid']: g for g in after['guests']}
assert all(g.get('config') == current[i].get('config') for i, g in previous.items()), 'Configuration mismatch; stop'
assert all(sorted(g.get('addresses', [])) == sorted(current[i].get('addresses', [])) for i, g in previous.items() if g.get('addresses')), 'Address regression; stop'
p.write_text(new)
try:
    subprocess.run(['systemctl', 'start', 'phoenix-inventory.service'], check=True, capture_output=True, timeout=90)
    live = json.loads(pathlib.Path('/opt/daemon/state/phoenix/inventory-current.json').read_text())
    assert identity(live) == identity(after)
except Exception:
    p.write_text(old)
    raise
print('Inventory updated; rollback checkpoint: ' + str(checkpoint))
