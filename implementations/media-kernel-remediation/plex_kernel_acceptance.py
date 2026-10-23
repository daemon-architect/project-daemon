"""Run locally as root on the Plex guest; output only allowlisted health facts."""
import json
import os
from pathlib import Path
import subprocess
import urllib.request
import xml.etree.ElementTree as ET


def cmd(args):
    return subprocess.run(args, capture_output=True, text=True, timeout=30)


def collect():
    preferences = Path('/var/lib/plexmediaserver/Library/Application Support/Plex Media Server/Preferences.xml')
    token = ET.parse(preferences).getroot().get('PlexOnlineToken')
    assert token
    result = {'boot_id': Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
              'running_kernel': os.uname().release,
              'plex_active': cmd(['systemctl', 'is-active', '--quiet', 'plexmediaserver']).returncode == 0,
              'permit_passed': cmd(['/usr/local/sbin/daemon-update-permit']).returncode == 0,
              'update_inactive': cmd(['systemctl', 'is-active', '--quiet', 'daemon-enterprise-security-update.service']).returncode != 0}
    for label, endpoint in [('sessions', '/status/sessions'), ('activities', '/activities'),
                            ('libraries', '/library/sections')]:
        request = urllib.request.Request('http://127.0.0.1:32400' + endpoint,
                                         headers={'X-Plex-Token': token})
        with urllib.request.urlopen(request, timeout=10) as response:
            data = ET.fromstring(response.read())
            result.setdefault('http', {})[label] = response.status
        if label != 'libraries':
            result[label] = int(data.get('size', str(len(list(data)))))
            continue
        checks = []
        for section in data.findall('Directory'):
            if section.get('title', '').lower() not in ('movies', 'tv shows', 'anime'):
                continue
            for location in section.findall('Location'):
                path = Path(location.get('path', ''))
                assert path.is_absolute()
                readable = path.is_dir()
                mount = cmd(['findmnt', '-J', '-T', str(path), '-o', 'FSTYPE'])
                fstypes = [x.get('fstype') for x in json.loads(mount.stdout)['filesystems']] if mount.returncode == 0 else []
                checks.append({'readable': readable, 'virtiofs_present': 'virtiofs' in fstypes})
        result['standard_library_mount_checks'] = checks
    selection = cmd(['grubby', '--default-kernel'])
    result['selected_kernel'] = os.path.basename(selection.stdout.strip()) if selection.returncode == 0 else None
    installed = cmd(['rpm', '-q', 'kernel-core', '--qf', '%{VERSION}-%{RELEASE}.%{ARCH}\n'])
    result['installed_kernels'] = installed.stdout.splitlines() if installed.returncode == 0 else []
    restart = cmd(['dnf', 'needs-restarting', '-r'])
    recognized = any(s in (restart.stdout + restart.stderr).lower()
                     for s in ('reboot is required', 'reboot should not be necessary',
                               'no core libraries or services', 'reboot is recommended'))
    result['reboot_required'] = restart.returncode == 1 if recognized and restart.returncode in (0, 1) else None
    result['checked_at'] = __import__('time').time()
    return result


if __name__ == '__main__':
    print(json.dumps(collect()))
