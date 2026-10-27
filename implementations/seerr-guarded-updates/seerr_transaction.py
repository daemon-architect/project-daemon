"""Bounded Seerr state snapshots and journaled, interrupt-recoverable release switches.

Container storage, build archives and logs are NOT application rollback inputs.
Unknown application-state layouts hold the update before stopping the service.
"""
import contextlib, hashlib, json, os, pathlib, signal, sqlite3, stat, time

FILES = ('settings.json', 'settings.old.json')
DBFILES = ('db.sqlite3', 'db.sqlite3-wal', 'db.sqlite3-shm')
MAX_FILE = 256 * 1024**2
MAX_TOTAL = 512 * 1024**2


def atomic(path, content, mode=0o600):
    path = pathlib.Path(path)
    temporary = path.with_name(path.name + '.pending')
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, mode)
    with os.fdopen(fd, 'wb') as f:
        os.fchmod(f.fileno(), mode); f.write(content); f.flush(); os.fsync(f.fileno())
    os.replace(temporary, path)
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try: os.fsync(fd)
    finally: os.close(fd)


@contextlib.contextmanager
def deadline(seconds):
    def expired(*_): raise TimeoutError('Application-state snapshot deadline exceeded')
    before = signal.signal(signal.SIGALRM, expired)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try: yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0); signal.signal(signal.SIGALRM, before)


def directory(path, uid):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    st = os.fstat(fd)
    if st.st_uid != uid or st.st_mode & 0o022:
        os.close(fd); raise ValueError('Unexpected application-state directory ownership or permissions')
    return fd


def copy_regular(fd, name, target, uid):
    source = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
    with os.fdopen(source, 'rb') as f:
        before = os.fstat(f.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_uid != uid or before.st_nlink != 1 or before.st_size > MAX_FILE:
            raise ValueError('Unsafe application-state file')
        size = 0
        with pathlib.Path(target).open('xb') as out:
            os.fchmod(out.fileno(), 0o600)
            for block in iter(lambda: f.read(1024**2), b''):
                size += len(block)
                if size > MAX_FILE: raise ValueError('Application-state size bound exceeded')
                out.write(block)
            out.flush(); os.fsync(out.fileno())
        after = os.fstat(f.fileno())
        identity = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
        if identity(before) != identity(after) or size != before.st_size:
            raise ValueError('Application state changed during stopped-service snapshot')
        return size


def validate_layout(data, uid):
    fd = directory(data, uid)
    try:
        names = set(os.listdir(fd))
        allowed = {'db', 'logs', '.config', '.local', 'seerr-review.oci.tar', *FILES}
        if names - allowed or not {'db', 'settings.json'} <= names:
            raise ValueError('Unreviewed application-state layout; update held')
        db = os.open('db', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
        try:
            if os.fstat(db).st_uid != uid or set(os.listdir(db)) - set(DBFILES):
                raise ValueError('Unreviewed database layout; update held')
        finally: os.close(db)
        # Never descend into rootless overlay/virtual filesystems. These exact
        # observed paths belong to build tooling, not Seerr settings/database.
        for parent, allowed_children in [('.config', {'containers', 'systemd'}), ('.local', {'share'}), ('.local/share', {'containers'})]:
            try: child = directory(pathlib.Path(data) / parent, uid)
            except FileNotFoundError: continue
            try:
                if set(os.listdir(child)) - allowed_children:
                    raise ValueError('Unreviewed build-storage layout; update held')
            finally: os.close(child)
    finally: os.close(fd)


def snapshot(data, target, uid):
    validate_layout(data, uid)
    target = pathlib.Path(target); target.mkdir(mode=0o700)
    fd = directory(data, uid); total = 0
    try:
        for name in FILES:
            if name not in os.listdir(fd): continue
            total += copy_regular(fd, name, target / name, uid)
            if not isinstance(json.loads((target / name).read_text()), dict):
                raise ValueError('Settings snapshot has unexpected schema')
        dbfd = os.open('db', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
        raw = target / 'raw'; raw.mkdir(mode=0o700)
        try:
            for name in DBFILES[:2]:
                if name in os.listdir(dbfd): total += copy_regular(dbfd, name, raw / name, uid)
        finally: os.close(dbfd)
        if total > MAX_TOTAL: raise ValueError('Application-state total bound exceeded')
        destination = target / 'db'; destination.mkdir(mode=0o700)
        with contextlib.closing(sqlite3.connect((raw / 'db.sqlite3').as_uri() + '?mode=ro', uri=True, timeout=3)) as source:
            source.execute('PRAGMA query_only=ON')
            if source.execute('PRAGMA quick_check').fetchall() != [('ok',)]:
                raise ValueError('Database snapshot integrity failed')
            with contextlib.closing(sqlite3.connect(destination / 'db.sqlite3')) as final:
                source.backup(final, pages=128, sleep=0.01)
                final.execute('PRAGMA journal_mode=DELETE')
                if final.execute('PRAGMA quick_check').fetchall() != [('ok',)]:
                    raise ValueError('Materialized database integrity failed')
        # Only private, known temporary database files are removed.
        for p in raw.iterdir(): p.unlink()
        raw.rmdir()
        paths = [p for p in target.rglob('*') if p.is_file()]
        manifest = {str(p.relative_to(target)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
        atomic(target / 'manifest.json', json.dumps(manifest).encode())
        return {'files': len(paths), 'bytes': sum(p.stat().st_size for p in paths), 'database_quick_check': True}
    finally: os.close(fd)


def restore(data, backup, uid, gid):
    data, backup = pathlib.Path(data), pathlib.Path(backup)
    manifest = json.loads((backup / 'manifest.json').read_text())
    if set(manifest) - {'settings.json', 'settings.old.json', 'db/db.sqlite3'} or not {'settings.json', 'db/db.sqlite3'} <= set(manifest):
        raise ValueError('Invalid completed snapshot manifest')
    for name, digest in manifest.items():
        p = backup / name; st = p.lstat()
        if not stat.S_ISREG(st.st_mode) or st.st_uid != os.geteuid() or hashlib.sha256(p.read_bytes()).hexdigest() != digest:
            raise ValueError('Snapshot integrity or ownership failed')
    fd = directory(data, uid)
    dbfd = os.open('db', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
    try:
        # All destinations are fixed names opened relative to held directory FDs.
        for parent, names in [(fd, FILES), (dbfd, DBFILES)]:
            for name in names:
                try: st = os.stat(name, dir_fd=parent, follow_symlinks=False)
                except FileNotFoundError: continue
                if not stat.S_ISREG(st.st_mode) or st.st_uid != uid or st.st_nlink != 1:
                    raise ValueError('Unsafe rollback destination')
        for name in DBFILES[1:]:
            try: os.unlink(name, dir_fd=dbfd)
            except FileNotFoundError: pass
        for name in FILES:
            if name not in manifest:
                try: os.unlink(name, dir_fd=fd)
                except FileNotFoundError: pass
        for name in manifest:
            parent = dbfd if name.startswith('db/') else fd
            leaf = pathlib.PurePosixPath(name).name; temporary = '.' + leaf + '.rollback'
            new = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=parent)
            with os.fdopen(new, 'wb') as f:
                os.fchown(f.fileno(), uid, gid); f.write((backup / name).read_bytes()); f.flush(); os.fsync(f.fileno())
            os.replace(temporary, leaf, src_dir_fd=parent, dst_dir_fd=parent); os.fsync(parent)
    finally: os.close(dbfd); os.close(fd)


class Transaction:
    def __init__(self, state, data, drop, uid, gid, run, health):
        self.state, self.data, self.drop = map(pathlib.Path, (state, data, drop))
        self.uid, self.gid, self.run, self.health = uid, gid, run, health
        self.journal = self.state / 'transaction.json'

    def save(self, value): atomic(self.journal, json.dumps(value).encode())

    def resume_gate(self):
        self.run(['systemctl', 'start', 'daemon-media-proton-gate.timer'])
        self.run(['systemctl', 'start', '--no-block', 'daemon-media-proton-gate.service'])

    def recover(self):
        if not self.journal.exists(): return {'state': 'no_transaction'}
        j = json.loads(self.journal.read_text())
        backup = pathlib.Path(j['backup'])
        if backup.parent != self.state or not backup.name.startswith('transaction-'):
            raise ValueError('Unexpected transaction checkpoint')
        if j['phase'] in ['accepted', 'rolled_back']:
            self.resume_gate(); return {'state': j['phase'], 'backup': str(backup)}
        if j['phase'] not in ['prepared', 'stopped', 'backing_up', 'switching', 'starting']:
            raise ValueError('Unknown transaction phase; manual inspection required')
        self.run(['systemctl', 'stop', 'daemon-media-proton-gate.timer', 'daemon-media-proton-gate.service'])
        self.run(['systemctl', 'stop', 'seerr'], timeout=50)
        old = bytes.fromhex(j['old_drop']) if j['old_drop'] is not None else None
        if j['phase'] in ['switching', 'starting']:
            if not j.get('snapshot_complete'): raise ValueError('Incomplete snapshot; rollback held')
            with deadline(30): restore(self.data, backup / 'data', self.uid, self.gid)
            if old is None: self.drop.unlink(missing_ok=True)
            else: atomic(self.drop, old, 0o644)
        elif (self.drop.read_bytes() if self.drop.exists() else None) != old:
            raise ValueError('Runtime selection changed outside this transaction; recovery held')
        self.run(['systemctl', 'daemon-reload'])
        self.run(['systemctl', 'start', 'seerr'], timeout=150)
        self.health(expected=j['previous_version'], timeout=120)
        j.update(phase='rolled_back', recovered_at=time.time()); self.save(j); self.resume_gate()
        return {'state': 'rolled_back', 'served_version': j['previous_version'], 'backup': str(backup)}

    def switch(self, candidate, previous_version, target_version, require_egress):
        validate_layout(self.data, self.uid)
        if self.journal.exists():
            previous = json.loads(self.journal.read_text())
            if previous.get('phase') not in ['accepted', 'rolled_back']:
                raise ValueError('Interrupted transaction must recover before another update')
        backup = self.state / ('transaction-' + str(time.time_ns())); backup.mkdir(mode=0o700)
        old = self.drop.read_bytes() if self.drop.exists() else None
        j = {'phase': 'prepared', 'started_at': time.time(), 'backup': str(backup), 'old_drop': old.hex() if old is not None else None,
             'previous_version': previous_version, 'target_version': target_version, 'snapshot_complete': False}
        self.save(j)
        try:
            self.run(['systemctl', 'stop', 'daemon-media-proton-gate.timer', 'daemon-media-proton-gate.service'])
            require_egress()
            self.run(['systemctl', 'stop', 'seerr'], timeout=50)
            j['phase'] = 'stopped'; self.save(j)
            j['phase'] = 'backing_up'; self.save(j)
            with deadline(30): summary = snapshot(self.data, backup / 'data', self.uid)
            j.update(snapshot_complete=True, snapshot=summary, phase='switching'); self.save(j)
            candidate = pathlib.Path(candidate)
            selection = '[Service]\nWorkingDirectory=' + str(candidate / 'app') + '\nExecStart=\nExecStart=' + str(candidate / 'node') + ' ' + str(candidate / 'app/dist/index.js') + '\n'
            atomic(self.drop, selection.encode(), 0o644)
            self.run(['systemctl', 'daemon-reload'])
            j['phase'] = 'starting'; self.save(j)
            self.run(['systemctl', 'start', 'seerr'], timeout=150)
            ready = self.health(expected=target_version, timeout=120)
            j.update(phase='accepted', finished_at=time.time()); self.save(j); self.resume_gate()
            return {'health': ready, 'backup': str(backup), 'snapshot': summary}
        except Exception:
            self.recover()
            raise
