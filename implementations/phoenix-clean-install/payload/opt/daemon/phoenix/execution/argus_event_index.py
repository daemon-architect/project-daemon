"""Bounded derived index for Phoenix detection details; original logs stay unchanged."""
import argparse, json, os, sqlite3, time, grp
from pathlib import Path

WINDOW = 32 * 1024 * 1024
MAX_ROWS = 50000
MAX_LINE = 1024 * 1024
SCOPE = 'Initial last 32 MiB of normalized events plus subsequent arrivals; last 50,000 structured detection records. Older source history is preserved in verified archives; this is a bounded live detection index.'


def normalized(event):
    if not isinstance(event, dict) or event.get('event_type') != 'argus-security-detection':
        return None
    if not isinstance(event.get('event_id'), str) or not 1 <= len(event['event_id']) <= 250:
        return None
    out = {k: event[k] for k in ('event_id', 'event_type', 'timestamp', 'severity', 'source', 'reason', 'implicated_assets') if k in event}
    sec = event.get('security') or {}
    out['security'] = {k: sec[k] for k in ('asset_resolution', 'dataset', 'module', 'network', 'rule', 'sensor') if k in sec}
    evidence = event.get('evidence') or {}
    out['evidence'] = {k: evidence[k] for k in ('authority', 'backend', 'document_id', 'index', 'reference') if k in evidence}
    # No raw body/message/original fields are indexed, even if a producer adds them.
    def strip(value):
        if isinstance(value, dict):
            return {k: strip(v) for k, v in value.items() if k.lower().rsplit('.', 1)[-1] not in {'message', 'original', 'payload', 'packet', 'body', 'password', 'token', 'secret'}}
        if isinstance(value, list):
            return [strip(v) for v in value]
        return value
    out = strip(out)
    body = json.dumps(out, separators=(',', ':'))
    return (out['event_id'], str(out.get('timestamp', '')), body) if len(body.encode()) <= 32768 else None


def update(source, database, status_path, window=WINDOW, max_rows=MAX_ROWS, reader_gid=None):
    started = time.monotonic()
    if reader_gid is None:
        reader_gid = grp.getgrnam("phoenix-web").gr_gid
    database.parent.mkdir(parents=True, exist_ok=True)
    os.umask(0o027)
    free = os.statvfs(database.parent)
    if free.f_bavail * free.f_frsize < 1024 ** 3:
        raise RuntimeError('Index deferred: preserve at least 1 GiB free storage')
    db = sqlite3.connect(database, timeout=10)
    database.chmod(0o640)
    os.chown(database, -1, reader_gid)
    # Read-only API access needs no directory writes or WAL sidecar creation.
    db.execute('PRAGMA journal_mode=DELETE')
    db.execute('PRAGMA synchronous=NORMAL')
    db.execute('PRAGMA max_page_count=32768')  # approximately 128 MiB with default pages
    db.execute('CREATE TABLE IF NOT EXISTS events (seq INTEGER PRIMARY KEY, event_id TEXT UNIQUE NOT NULL, observed_at TEXT, body TEXT NOT NULL)')
    db.execute('CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL)')
    meta = dict(db.execute('SELECT key,value FROM metadata'))
    inserted = skipped = parsed = 0
    with source.open('rb') as stream:
        info = os.fstat(stream.fileno())
        identity = str(info.st_dev) + ':' + str(info.st_ino)
        cursor = int(meta.get('cursor', '-1'))
        reset = meta.get('identity') != identity or cursor < 0 or cursor > info.st_size
        if reset:
            cursor = max(0, info.st_size - window)
            stream.seek(cursor)
            if cursor:
                stream.readline()
                cursor = stream.tell()
        else:
            stream.seek(cursor)
        initial = cursor
        batch = []
        while stream.tell() - initial < window and time.monotonic() - started < 20:
            before = stream.tell()
            line = stream.readline(MAX_LINE + 1)
            if not line:
                break
            if len(line) > MAX_LINE:
                while line and not line.endswith(b'\n'):
                    line = stream.readline(MAX_LINE + 1)
                skipped += 1
                cursor = stream.tell()
                continue
            if not line.endswith(b'\n'):
                stream.seek(before)
                break
            cursor = stream.tell()
            try:
                item = normalized(json.loads(line))
            except (ValueError, TypeError, AttributeError):
                skipped += 1
                continue
            parsed += 1
            if item:
                batch.append(item)
            if len(batch) >= 500:
                count = db.execute('SELECT COUNT(*) FROM events').fetchone()[0]
                trim = max(0, count + len(batch) - max_rows)
                if trim:
                    db.execute('DELETE FROM events WHERE seq IN (SELECT seq FROM events ORDER BY seq LIMIT ?)', (trim,))
                old = db.total_changes
                db.executemany('INSERT OR IGNORE INTO events(event_id,observed_at,body) VALUES(?,?,?)', batch)
                inserted += db.total_changes - old
                batch = []
        if batch:
            count = db.execute('SELECT COUNT(*) FROM events').fetchone()[0]
            trim = max(0, count + len(batch) - max_rows)
            if trim:
                db.execute('DELETE FROM events WHERE seq IN (SELECT seq FROM events ORDER BY seq LIMIT ?)', (trim,))
            old = db.total_changes
            db.executemany('INSERT OR IGNORE INTO events(event_id,observed_at,body) VALUES(?,?,?)', batch)
            inserted += db.total_changes - old
        count = db.execute('SELECT COUNT(*) FROM events').fetchone()[0]
        report = {'available': True, 'observed_at': time.time(), 'scope': SCOPE, 'indexed_records': count, 'inserted': inserted, 'parsed': parsed, 'skipped': skipped, 'cursor': cursor, 'source_bytes': info.st_size, 'backlog_bytes': max(0, info.st_size-cursor), 'source_rotation_detected': reset, 'duration_seconds': round(time.monotonic()-started, 3)}
        db.executemany('INSERT OR REPLACE INTO metadata(key,value) VALUES(?,?)', [('identity', identity), ('cursor', str(cursor)), ('status', json.dumps(report))])
        db.commit()
    db.close()
    temp = status_path.with_suffix('.tmp')
    temp.write_text(json.dumps(report))
    temp.chmod(0o640)
    os.chown(temp, -1, reader_gid)
    os.replace(temp, status_path)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=Path('/opt/daemon/state/events/events.jsonl'))
    parser.add_argument('--database', type=Path, default=Path('/opt/daemon/state/phoenix/argus-event-index.sqlite'))
    parser.add_argument('--status', type=Path, default=Path('/opt/daemon/state/phoenix/argus-event-index-current.json'))
    args = parser.parse_args()
    print(json.dumps(update(args.source, args.database, args.status)))
