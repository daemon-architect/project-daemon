#!/usr/bin/python3
"""Bound replica reads without weakening whole-file verification."""
import hashlib
import sys
import time


def blocks(reader, rate, clock=time.monotonic, sleep=time.sleep):
    if not isinstance(rate, int) or rate <= 0:
        raise ValueError('A positive integer byte rate is required')
    # Pace each block independently: slow storage cannot accumulate burst credit.
    while True:
        started = clock()
        data = reader.read(min(rate, 1024 * 1024))
        if not data:
            return
        sleep(max(0, len(data) / rate - (clock() - started)))
        yield data


def digest(path, rate):
    checksum = hashlib.sha256()
    with path.open('rb') as reader:
        for data in blocks(reader, rate):
            checksum.update(data)
    return checksum.hexdigest()


if __name__ == '__main__':
    from pathlib import Path
    if len(sys.argv) != 3:
        raise SystemExit('Usage: daemon_replica_io.py FILE BYTES_PER_SECOND')
    with Path(sys.argv[1]).open('rb') as reader:
        for data in blocks(reader, int(sys.argv[2])):
            sys.stdout.buffer.write(data)
        sys.stdout.buffer.flush()
