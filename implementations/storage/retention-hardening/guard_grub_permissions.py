#!/usr/bin/env python3
"""Restrict generated GRUB configuration without reading or changing its contents."""
import json
import os
import stat
from pathlib import Path


def protect(path=Path('/boot/grub/grub.cfg')):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or before.st_uid != 0 or before.st_gid != 0:
            raise RuntimeError('Unexpected boot configuration ownership/type')
        changed = stat.S_IMODE(before.st_mode) != 0o600
        if changed:
            os.fchmod(fd, 0o600)
        after = os.fstat(fd)
        assert stat.S_IMODE(after.st_mode) == 0o600
        assert (before.st_ino, before.st_size, before.st_mtime_ns) == (after.st_ino, after.st_size, after.st_mtime_ns)
        return {'changed': changed, 'mode': '0600', 'content_metadata_unchanged': True}
    finally:
        os.close(fd)


if __name__ == '__main__':
    print(json.dumps(protect()))
