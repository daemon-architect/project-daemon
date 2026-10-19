"""Read-only local comparison; supply mounted immutable snapshot paths privately."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess


def fingerprint(path):
    flags = os.O_RDONLY | os.O_NOFOLLOW
    fd = os.open(path, flags)
    with os.fdopen(fd, "rb") as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode):
            raise ValueError("Regular file required")
        digest = hashlib.sha256()
        for block in iter(lambda: stream.read(8 * 1024**2), b""):
            digest.update(block)
        after = os.fstat(stream.fileno())
        if (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (after.st_size, after.st_mtime_ns, after.st_ctime_ns):
            raise ValueError("File changed during verification")
    return before, digest.digest()


def compare(source, destination, compression=False):
    a, ah = fingerprint(source)
    b, bh = fingerprint(destination)
    checks = {"size_matches": a.st_size == b.st_size,
              "sha256_matches": ah == bh,
              "ownership_matches": (a.st_uid, a.st_gid) == (b.st_uid, b.st_gid),
              "mode_matches": stat.S_IMODE(a.st_mode) == stat.S_IMODE(b.st_mode)}
    if compression:
        checks["zstd_integrity"] = subprocess.run(
            ["zstd", "--test", "--quiet", "--", str(destination)],
            capture_output=True, timeout=1800).returncode == 0
    return {"state": "PASS" if all(checks.values()) else "FAIL",
            "size_bytes": a.st_size, "checks": checks,
            "scope": "Single file; not archive-format validation, VM boot or application restore"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--copy", type=Path, required=True)
    parser.add_argument("--zstd", action="store_true")
    args = parser.parse_args()
    os.nice(15)
    try:
        result = compare(args.source, args.copy, args.zstd)
    except Exception as error:
        result = {"state": "ERROR", "error_type": type(error).__name__}
    print(json.dumps(result))
    return 0 if result["state"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
