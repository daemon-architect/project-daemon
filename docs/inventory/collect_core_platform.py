"""Read-only local platform inventory. No hostnames, addresses, serials or credentials."""
import json
from pathlib import Path
import subprocess
import time

os_info = {}
for line in Path('/etc/os-release').read_text().splitlines():
    if '=' in line:
        key, value = line.split('=', 1)
        if key in ['ID', 'VERSION_ID', 'PRETTY_NAME']:
            os_info[key] = value.strip('"')
cpu = {}
result = subprocess.run(['lscpu', '-J'], capture_output=True, text=True, timeout=10)
if result.returncode == 0:
    allowed = ['Architecture', 'CPU(s)', 'Model name', 'Socket(s)',
               'Core(s) per socket', 'Thread(s) per core', 'Hypervisor vendor',
               'Virtualization type']
    for row in json.loads(result.stdout)['lscpu']:
        key = row['field'].rstrip(':')
        if key in allowed:
            cpu[key] = row['data']
memory = int(next(line.split()[1] for line in Path('/proc/meminfo').read_text().splitlines()
                  if line.startswith('MemTotal:'))) * 1024
hardware = {}
for key in ['sys_vendor', 'product_name', 'board_vendor', 'board_name']:
    try:
        hardware[key] = (Path('/sys/class/dmi/id') / key).read_text().strip()
    except OSError:
        hardware[key] = 'UNAVAILABLE'
versions = {}
if Path('/etc/version').exists():
    versions['platform'] = Path('/etc/version').read_text().strip()
if Path('/usr/bin/pveversion').exists():
    result = subprocess.run(['pveversion'], capture_output=True, text=True, timeout=10)
    if result.returncode == 0:
        versions['hypervisor'] = result.stdout.strip()
print(json.dumps({'checked_at': time.time(), 'os': os_info,
                  'kernel': subprocess.check_output(['uname', '-r'], text=True).strip(),
                  'cpu': cpu, 'guest_or_host_visible_memory_bytes': memory,
                  'hardware': hardware, 'platform_versions': versions}, indent=2))
