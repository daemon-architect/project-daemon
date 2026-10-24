"""Install the reviewed extension into the existing owner; never restart services."""
import argparse, fcntl, hashlib, json, os, pathlib, shutil, tempfile, time
from patch_observer import patch, BLOCK

OWNER = pathlib.Path('/usr/local/sbin/daemon-internet-update-control')
EXPECTED_BASE = 'd85288f5cbe3fc77c29e644b67ab87106be9eeda3ccf2fef8e9f3a62d780dd5d'
FILES = {'runtime_probe.py': pathlib.Path('/usr/local/libexec/daemon-library-activation-probe.py'),
         'runtime_observer.py': pathlib.Path('/usr/local/libexec/daemon_library_observer.py')}

def digest(data): return hashlib.sha256(data).hexdigest()

def plan(owner, helpers):
    text = owner.decode()
    if 'daemon_library_observer.observe' in text:
        assert text.count(BLOCK) == 1, 'Unexpected installed hook'
        assert digest(text.replace(BLOCK, '').encode()) == EXPECTED_BASE, 'Owner changed; review successor'
        assert all(p.exists() and p.read_bytes() == data for p, data in helpers.items()), 'Helper mismatch'
        return None
    assert digest(owner) == EXPECTED_BASE, 'Unreviewed owner version'
    assert all(not p.exists() for p in helpers), 'Existing helper requires reviewed upgrade'
    return patch(text).encode()

def atomic(path, data, mode):
    fd, tmp = tempfile.mkstemp(prefix='.' + path.name + '-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(data); f.flush(); os.fsync(f.fileno())
        os.chmod(tmp, mode); os.replace(tmp, path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--check', action='store_true'); args = parser.parse_args()
    assert os.geteuid() == 0, 'Run on the controller as root'
    source = pathlib.Path(__file__).resolve().parent
    helpers = {dest: (source / name).read_bytes() for name, dest in FILES.items()}
    for dest, data in helpers.items(): compile(data, str(dest), 'exec')
    from runtime_observer import targets
    rows = targets(pathlib.Path('/usr/local/sbin/daemon-enterprise-vulnerability-monitor').read_text())
    assert len(rows) == 11
    with pathlib.Path('/var/lib/daemon/internet-updates/lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        before = OWNER.read_bytes(); changed = plan(before, helpers)
        if args.check or changed is None:
            print(json.dumps({'installed': changed is None, 'eligible': True, 'changed': False})); return
        checkpoint = pathlib.Path('/var/backups/daemon') / ('library-observer-' + str(time.time_ns()))
        checkpoint.mkdir(mode=0o700, parents=True); shutil.copy2(OWNER, checkpoint / OWNER.name)
        mode = OWNER.stat().st_mode & 0o777; installed = []
        try:
            for dest, data in helpers.items():
                atomic(dest, data, 0o644); installed.append(dest)
            assert OWNER.read_bytes() == before, 'Concurrent owner change'
            atomic(OWNER, changed, mode)
        except BaseException:
            if OWNER.read_bytes() == changed: atomic(OWNER, before, mode)
            for dest in installed:
                if dest.read_bytes() == helpers[dest]: dest.unlink()
            raise
        print(json.dumps({'installed': True, 'changed': True, 'checkpoint': str(checkpoint),
                          'services_restarted': False, 'new_timer': False}))

if __name__ == '__main__': main()
