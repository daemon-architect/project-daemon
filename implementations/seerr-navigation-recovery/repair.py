#!/usr/bin/python3
"""Apply narrow Seerr compatibility repairs before its service starts."""
import grp
import json
import os
from pathlib import Path
import subprocess

OLD = """          const preloadResponse = await event.preloadResponse;
          if (preloadResponse) {
            return preloadResponse;
          }
"""
NEW = """          // DAEMON: a failed preload must not suppress the normal request.
          let preloadResponse;
          try {
            preloadResponse = await event.preloadResponse;
          } catch (_) {
            // Safari may reject navigation preload while ordinary fetch works.
          }
          if (preloadResponse) {
            return preloadResponse;
          }
"""

def patched(source):
    if NEW in source:
        return source, 'already_applied'
    if source.count(OLD) != 1:
        return source, 'upstream_changed_review_required'
    return source.replace(OLD, NEW, 1), 'applied'

def main():
    cwd = Path(subprocess.check_output(
        ['systemctl', 'show', 'seerr.service', '-p', 'WorkingDirectory', '--value'],
        text=True).strip()).resolve()
    assert cwd.is_relative_to('/opt/daemon-seerr'), 'Unexpected runtime location'
    worker = cwd / 'public/sw.js'
    before = worker.read_text()
    after, result = patched(before)
    if after != before:
        # Save the original beside the public asset, but outside the served tree.
        backup = cwd.parent / 'daemon-sw-original.js'
        if not backup.exists():
            backup.write_text(before)
            backup.chmod(0o600)
        st = worker.stat()
        temp = worker.with_suffix('.daemon-new')
        temp.write_text(after)
        os.chown(temp, st.st_uid, st.st_gid)
        temp.chmod(st.st_mode & 0o777)
        temp.replace(worker)
    directory = Path('/etc/daemon/seerr')
    bundle = directory / 'internal-ca-bundle.pem'
    content = bundle.read_text()
    assert 'BEGIN CERTIFICATE' in content and 'PRIVATE KEY' not in content
    assert not directory.is_symlink() and not bundle.is_symlink()
    # Traverse this directory as Seerr, without exposing its directory listing.
    os.chown(directory, 0, grp.getgrnam('seerr').gr_gid)
    directory.chmod(0o710)
    subprocess.run(['runuser', '-u', 'seerr', '--', 'test', '-r', str(bundle)], check=True)
    print(json.dumps({'service_worker': result, 'ca_bundle_readable_as_seerr': True}))

if __name__ == '__main__':
    main()
