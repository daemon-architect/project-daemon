#!/usr/bin/python3
"""Install/check only the Wazuh Rocky metadata-cache policy; never update packages."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import stat
import subprocess
import time
import repository_policy


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    import json
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply', action='store_true', help='Default is verification only')
    args = parser.parse_args()
    if os.geteuid() != 0:
        raise PermissionError('root required')
    if not Path('/etc/rocky-release').is_file():
        raise RuntimeError('Rocky Linux prerequisite missing')
    os_release = dict(line.split('=', 1) for line in Path('/etc/os-release').read_text().splitlines() if '=' in line)
    if os_release.get('ID', '').strip(chr(34)) != 'rocky' or not os_release.get('VERSION_ID', '').strip(chr(34)).startswith('9.'):
        raise RuntimeError('This implementation is accepted only on Rocky Linux 9')
    source = Path(__file__).resolve().parent
    wanted = {
        Path('/usr/local/lib/daemon/repository_policy.py'): source / 'repository_policy.py',
        Path('/etc/systemd/system/dnf-makecache.service.d/daemon-cache-bounds.conf'): source / 'cache-bounds.conf',
    }
    for dst, src in wanted.items():
        if dst.exists() or dst.is_symlink():
            st = dst.lstat()
            if not stat.S_ISREG(st.st_mode) or st.st_uid != 0 or st.st_mode & 0o022:
                raise ValueError('unsafe existing destination')
            if digest(dst) != digest(src):
                raise ValueError('unknown existing implementation; review before replacement')
    if not args.apply:
        assert all(p.is_file() and digest(p) == digest(src) for p, src in wanted.items())
        repository_policy.apply('/etc/yum.repos.d', check=True)
        print(json.dumps({'installed_sources_match': True, 'repository_policy_matches': True, 'changed': False}))
        return
    active = subprocess.check_output(['systemctl', 'show', 'dnf-makecache.service', '-p', 'ActiveState', '--value'], text=True).strip()
    if active in ('active', 'activating', 'deactivating'):
        raise RuntimeError('wait for active metadata job before installation')
    backup = Path('/var/backups/daemon') / ('wazuh-metadata-' + str(time.time_ns()))
    backup.mkdir(mode=0o700, parents=True)
    repositories = [Path('/etc/yum.repos.d') / n for n in repository_policy.FILES]
    for path in repositories:
        st = path.lstat()
        if not stat.S_ISREG(st.st_mode) or st.st_uid != 0 or st.st_mode & 0o022:
            raise ValueError('unsafe repository source')
        repository_policy.secure_text(path.read_text())
        shutil.copy2(path, backup / path.name)
    created = []
    try:
        for dst, src in wanted.items():
            if not dst.exists():
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dst)
                dst.chmod(0o644)
                created.append(dst)
        result = repository_policy.apply('/etc/yum.repos.d')
        subprocess.run(['systemd-analyze', 'verify', 'dnf-makecache.service'], check=True, capture_output=True, timeout=30)
        subprocess.run(['systemctl', 'daemon-reload'], check=True, timeout=30)
    except BaseException:
        for path in repositories:
            shutil.copy2(backup / path.name, path)
        for path in created:
            path.unlink()
        subprocess.run(['systemctl', 'daemon-reload'], check=True, timeout=30)
        raise
    print(json.dumps({'installed': True, 'checkpoint': str(backup), 'policy': result, 'packages_installed': False, 'native_job_started': False}))


if __name__ == '__main__':
    main()
