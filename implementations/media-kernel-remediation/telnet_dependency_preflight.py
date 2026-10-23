"""Read-only dependency check; no source contents, identities or secrets output."""
import json
import os
from pathlib import Path
import re
import subprocess

packages = ['telnet', 'inetutils-telnet']
query = subprocess.run(['dpkg-query', '-W', '-f=${binary:Package}\t${db:Status-Abbrev}\t${Version}\n', *packages],
                       capture_output=True, text=True, timeout=20)
installed = []
for line in query.stdout.splitlines():
    parts = line.split('\t')
    if len(parts) == 3 and parts[1].startswith('ii'):
        installed.append(parts[0])
report = {'installed_clients': installed, 'active_source_reference_count': 0,
          'source_files_checked': 0, 'simulation_remove_packages': [], 'simulation_available': True}
ignore = {'node_modules', '.git', '.venv', 'venv', '__pycache__', 'cache', 'caches', 'state', 'secrets',
          'backups', 'pcap', 'vendor', 'dist', 'build'}
pattern = re.compile(r'(?i)(?:[\s\[\(\x27\x22;]|^)(?:/usr/bin/)?telnet(?:[\s\x27\x22,;]|$)')
for root in ['/etc/systemd/system', '/etc/cron.d', '/usr/local/sbin', '/usr/local/bin',
             '/usr/local/libexec', '/opt/daemon']:
    for directory, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = [x for x in dirs if x not in ignore and not Path(directory, x).is_symlink()]
        for name in files:
            p = Path(directory, name)
            if p.is_symlink() or not p.is_file() or p.stat().st_size > 524288:
                continue
            if p.suffix not in ('.py', '.sh', '.service', '.timer', '.conf', ''):
                continue
            try:
                text = p.read_text()
            except (OSError, UnicodeError):
                continue
            report['source_files_checked'] += 1
            if pattern.search(text):
                report['active_source_reference_count'] += 1
if installed:
    simulation = subprocess.run(['apt-get', '-s', 'remove', *installed], capture_output=True, text=True, timeout=30)
    report['simulation_available'] = simulation.returncode == 0
    report['simulation_remove_packages'] = re.findall(r'^Remv ([^\s]+)', simulation.stdout, re.M)
    report['simulation_install_packages'] = re.findall(r'^Inst ([^\s]+)', simulation.stdout, re.M)
print(json.dumps(report))
