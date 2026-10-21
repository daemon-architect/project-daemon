#!/usr/bin/python3
"""Keep two verified critical-VM backup sets on Forge local storage.

This copies completed Arrakis backups. It never touches a live VM disk.
"""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time


SOURCE = Path('/mnt/pve/BACKUP/dump')
DEST = Path('/var/lib/daemon/off-arrakis-recovery')
METRICS = Path('/var/lib/daemon/node-exporter-textfile/daemon_critical_replica.prom')
VMIDS = (500, 501, 521, 522, 523, 525, 540)
RESERVE = 20 * 1024**3


def copy_verified(source, target):
    before = source.stat()
    digest = hashlib.sha256()
    with source.open('rb') as reader, target.open('xb') as writer:
        target.chmod(0o600)
        for block in iter(lambda: reader.read(8 * 1024**2), b''):
            digest.update(block)
            writer.write(block)
        writer.flush()
        os.fsync(writer.fileno())
    after = source.stat()
    assert (before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns), 'Source changed during copy'
    assert target.stat().st_size == before.st_size, 'Copy length mismatch'
    with target.open('rb') as reader:
        assert hashlib.file_digest(reader, 'sha256').hexdigest() == digest.hexdigest(), 'Copy checksum mismatch'
    return {'file': target.name, 'bytes': before.st_size, 'sha256': digest.hexdigest()}


def verify_archive(path, vmid):
    decoder = subprocess.Popen(['zstd', '-dc', '--', str(path)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        result = subprocess.run(['vma', 'verify', '-'], stdin=decoder.stdout, capture_output=True, timeout=300)
    finally:
        decoder.stdout.close()
    decoder.wait(timeout=15)
    assert result.returncode == 0 and decoder.returncode == 0, f'VMA or compressed archive verification failed for VM {vmid}'


def select_sources():
    assert SOURCE.is_dir() and os.path.ismount('/mnt/pve/BACKUP'), 'Arrakis BACKUP mount unavailable'
    selected = {}
    pattern = re.compile(r'vzdump-qemu-(\d+)-.+\.vma\.zst$')
    for path in SOURCE.glob('vzdump-qemu-*.vma.zst'):
        match = pattern.fullmatch(path.name)
        if not match:
            continue
        vmid = int(match.group(1))
        if vmid not in VMIDS:
            continue
        if vmid not in selected or path.stat().st_mtime_ns > selected[vmid].stat().st_mtime_ns:
            selected[vmid] = path
    assert set(selected) == set(VMIDS), 'A critical VM backup is missing'
    now = time.time()
    for vmid, path in selected.items():
        log = path.with_suffix('').with_suffix('.log')
        assert log.is_file() and f'Finished Backup of VM {vmid}' in log.read_text(errors='replace')[-5000:], 'Backup completion log absent'
        maximum_age = (35 * 24 if vmid == 500 else 48) * 3600
        assert 0 <= now - path.stat().st_mtime < maximum_age, 'Backup exceeds its daily or offline-root monthly freshness policy'
    total = sum(p.stat().st_size for p in selected.values())
    assert os.path.ismount(DEST), 'Dedicated Forge replica filesystem unavailable'
    available = os.statvfs(DEST)
    # Two retained sets plus one staged set must fit without using the reserve.
    max_set = (available.f_blocks * available.f_frsize - RESERVE) // 3
    assert total <= max_set, f'Critical set {total} bytes exceeds three-set capacity policy {max_set} bytes'
    assert available.f_bavail * available.f_frsize >= total + RESERVE, 'Forge local free-space reserve would be breached'
    return selected, total


def metric(success, completed=0):
    METRICS.parent.mkdir(parents=True, exist_ok=True)
    text = ('# TYPE daemon_critical_replica_success gauge\n'
            f'daemon_critical_replica_success {int(success)}\n'
            '# TYPE daemon_critical_replica_completed_timestamp_seconds gauge\n'
            f'daemon_critical_replica_completed_timestamp_seconds {int(completed)}\n')
    temp = METRICS.with_suffix('.new')
    temp.write_text(text)
    temp.chmod(0o644)
    temp.replace(METRICS)


def run():
    os.umask(0o077)
    DEST.mkdir(parents=True, exist_ok=True, mode=0o700)
    DEST.chmod(0o700)
    with (DEST / '.lock').open('a+b') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        previous = 0
        link = DEST / 'latest'
        if link.is_symlink():
            prior = DEST / os.readlink(link)
            manifest = prior / 'manifest.json'
            if manifest.is_file():
                previous = int(json.loads(manifest.read_text()).get('completed_at', 0))
        try:
            selected, total = select_sources()
            stamp = str(time.time_ns())
            staging = DEST / ('staging-' + stamp)
            staging.mkdir(mode=0o700)
            files = []
            try:
                for vmid in VMIDS:
                    source = selected[vmid]
                    archive = copy_verified(source, staging / source.name)
                    verify_archive(staging / source.name, vmid)
                    log = source.with_suffix('').with_suffix('.log')
                    log_receipt = copy_verified(log, staging / log.name)
                    files.append({'source_completed_at': source.stat().st_mtime, 'maximum_source_age_hours': 35*24 if vmid==500 else 48, 'vmid': vmid, 'archive': archive, 'completion_log': log_receipt})
                completed = int(time.time())
                manifest = {'completed_at': completed, 'source': str(SOURCE), 'storage': 'Forge dedicated local recovery filesystem', 'vmids': VMIDS, 'archive_bytes': total, 'verified': 'source/destination SHA-256 and native VMA verification through zstd', 'files': files}
                target = staging / 'manifest.json'
                target.write_text(json.dumps(manifest, indent=2))
                target.chmod(0o600)
                final = DEST / ('set-' + stamp)
                staging.rename(final)
                temp_link = DEST / ('.latest-' + stamp)
                temp_link.symlink_to(final.name)
                temp_link.replace(link)
                metric(True, completed)
                complete = sorted((p for p in DEST.glob('set-*') if p.is_dir() and (p / 'manifest.json').is_file()), key=lambda p: p.name)
                for old in complete[:-2]:
                    assert old.parent == DEST and old.name.startswith('set-')
                    shutil.rmtree(old)
                print(json.dumps({'success': True, 'vmids': VMIDS, 'archive_gib': round(total / 1024**3, 2), 'set': str(final), 'completed_at': completed, 'retained_sets': min(len(complete), 2)}))
            except Exception:
                if staging.is_dir():
                    shutil.rmtree(staging)
                raise
        except Exception:
            metric(False, previous)
            raise


if __name__ == '__main__':
    run()
