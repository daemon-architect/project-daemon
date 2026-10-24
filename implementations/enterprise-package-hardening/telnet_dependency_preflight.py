"""Read-only dependency check; no source contents, identities or secrets output."""
import json
import hashlib
import os
from pathlib import Path
import re
import subprocess

# Exact deployed files were reviewed as description-only metadata and a non-executable
# dpkg inventory. Any content/path/mode drift is a blocker, not an ignored match.
REVIEWED_PASSIVE = {
    '/opt/daemon/phoenix-tools/core.py': {
        'sha256': '038da01a99ff31dbc435b0159ab73a10e35230eb5712ded41b3cf92dec69bc1a',
        'reason': 'Reviewed scanner profile description; command construction does not consume it',
        'non_executable': False},
    '/opt/daemon/range/packages/enterprise-01/guest-status': {
        'sha256': 'b8a1d61157167adea4e9863c14f3b97584265385ac70530bbfef061f0973fed6',
        'reason': 'Reviewed non-executable dpkg inventory data',
        'non_executable': True},
}

def passive_reference(path, text):
    review = REVIEWED_PASSIVE.get(str(path))
    if not review or hashlib.sha256(text.encode()).hexdigest() != review['sha256']:
        return None
    if review['non_executable'] and path.stat().st_mode & 0o111:
        return None
    return review['reason']


def collect():
    packages = ['telnet', 'inetutils-telnet']
    query = subprocess.run(['dpkg-query', '-W', '-f=${binary:Package}\t${db:Status-Abbrev}\t${Version}\n', *packages],
                           capture_output=True, text=True, timeout=20)
    installed = []
    for line in query.stdout.splitlines():
        parts = line.split('\t')
        if len(parts) == 3 and parts[1].startswith('ii'):
            installed.append(parts[0])
    report = {'installed_clients': installed, 'active_source_reference_count': 0,
              'passive_source_reference_count': 0, 'source_files_checked': 0, 'simulation_remove_packages': [], 'simulation_available': True}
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
                    if passive_reference(p, text):
                        report['passive_source_reference_count'] += 1
                    else:
                        report['active_source_reference_count'] += 1
    if installed:
        simulation = subprocess.run(['apt-get', '-s', 'remove', *installed], capture_output=True, text=True, timeout=30)
        report['simulation_available'] = simulation.returncode == 0
        report['simulation_remove_packages'] = re.findall(r'^Remv ([^\s]+)', simulation.stdout, re.M)
        report['simulation_install_packages'] = re.findall(r'^Inst ([^\s]+)', simulation.stdout, re.M)
    return report


if __name__ == '__main__':
    print(json.dumps(collect()))
