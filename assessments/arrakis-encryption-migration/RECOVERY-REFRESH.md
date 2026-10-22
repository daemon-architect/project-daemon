# Refresh independent recovery before production cutover

> **Status reconciled 22 October 2026:** **Historical migration-phase record.** Production migration, scheduled recovery acceptance and subsequent original retirement are complete. The phase-local pending statements below describe the earlier checkpoint, not the current backlog. See [final retirement acceptance](../../implementations/verified-original-retirement/README.md) and [rolling verification](../../implementations/rolling-recovery-retention/README.md). Do not rerun one-time migration/deletion commands from an old phase record. [Current delivery status](../../docs/CURRENT-STATUS.md).

## Current checkpoint — 20 October 2026

The thirteen Arrakis working datasets finished their online catch-up. Automatic acceptance passed 25 bounded content samples, all root ACLs, and the four empty/container structure checks against the catch-up snapshot. Original datasets and production paths remain unchanged.

Caladan still held an older recovery point. Native incremental dry runs estimate 1,355,583,476,000 bytes to reach the accepted Arrakis catch-up point. Thirteen source/destination baseline snapshot GUIDs match. Destination encryption, loaded keys, read-only properties and absence of partial receives passed. Available recovery capacity was approximately 4.79 TB, exceeding the estimated transfer plus the 2 TiB reserve. These are checkpoint measurements, not permanent capacity guarantees.

Seven of eight native recovery tasks have since finished; the large backup task is running at this checkpoint. Automatic cross-host content verification is waiting. Neither snapshot transfer nor bounded acceptance authorizes deleting originals or declaring production encryption complete.

## Implemented sequence

1. Produce a private expected manifest with the accepted snapshot name, common baseline name, relative dataset hierarchy, baseline and latest GUIDs, and native incremental estimates. Validate it against both NAS systems before deployment. Keep this manifest inside the protected operations workspace.
2. Run `recovery_refresh_worker.py` with its private runtime directory as its single argument. It uses the existing eight manual native replication tasks and never enables scheduled replication. It verifies their target mappings, non-destructive settings, pool health, keys and available reserve.
3. Each task temporarily selects exactly the baseline and accepted catch-up snapshots. The task retains all destination snapshots (`retention_policy=NONE`), remains read-only, and cannot replicate from scratch. Small roots run first. After each native task succeeds, verify latest GUIDs and safety properties, then restore its prior snapshot filter. A failure stops the coordinator and preserves the current narrow filter for diagnosis; it does not delete, force rollback or launch the next task.
4. Generate the private file sample manifest with `recovery_sample_manifest.py` on Arrakis. This emits file paths, metadata and digests to stdout, so use `umask 077` and redirect to a protected file, never a terminal, report or Git artifact. Transfer only through the established authorized internal transport. It samples immutable accepted snapshots, not live-changing files.
5. Run `recovery_content_verifier.py` once with the same protected runtime directory on Caladan. It waits up to twelve hours for native snapshot identity acceptance, checks the snapshot reference, then verifies thirteen snapshot-root ACLs and 25 bounded file-region/metadata/ACL samples. It records aggregate counts only. A mismatch, stale transfer or deadline stops acceptance. This is not a full-file checksum sweep or new application restore test.
6. `recovery_refresh_observer.py` runs once per minute through native cron. It exposes only bounded status/counts/timestamps in `/var/run/daemon-arrakis-recovery-refresh.json`. The existing forced-command network observer adds this receipt to its payload; the existing Phoenix collector reads it without a new SSH permission or polling path. `recovery_refresh_incidents.py` reports failed, unavailable or stale refresh evidence. Six failure-model tests pass.

## Native launch pattern

Run through the already authorized TrueNAS administrative transport. Stage reviewed workers in a private directory; the directory requires `expected.json`, and content verification additionally requires `sample-manifest.json`. Both are private inputs, not provided as public production configuration. Validate the snapshot identities and reserves before populating them. Use the actual task IDs returned by native APIs rather than copying checkpoint IDs.

The native launch pattern below applies independently to each one-shot worker. It pins the executable source hash. Record returned cron and job IDs locally. Do not launch a second coordinator while the first is running.

```python
import hashlib, pathlib, shlex
from truenas_api_client import Client
runtime = pathlib.Path('<PROTECTED_RUNTIME_DIRECTORY>')
worker = runtime / 'worker.py'
body = ('import pathlib,hashlib,sys;p=pathlib.Path(' + repr(str(worker)) +
        ');s=p.read_bytes();assert hashlib.sha256(s).hexdigest()==' +
        repr(hashlib.sha256(worker.read_bytes()).hexdigest()) +
        ';sys.argv=[str(p),' + repr(str(runtime)) +
        '];exec(compile(s,str(p),"exec"))')
with Client(log_py_exceptions=False) as c:
    task = c.call('cronjob.create', {
        'user': 'root', 'command': 'python3 -c ' + shlex.quote(body),
        'description': 'Reviewed recovery refresh; no cutover',
        'enabled': False, 'stdout': False, 'stderr': False})
    job_id = c.call('cronjob.run', task['id'])
```

The observer uses the same pinning pattern with a one-minute native cron schedule. Keep its configured hash aligned with the installed worker after a reviewed update. Raw manifests, native errors, SSH material and task configuration remain local. Repository receipts contain only allowlisted outcomes.

## Monitoring, limits and rollback

The existing one-minute Caladan migration guard continues to monitor reserve, pool health and encryption. This installed native replication release does not support aborting replication through `core.job_abort`. Its established guard disables unsafe migration tasks and terminates only the corresponding resumable receive processes. Do not substitute a broad process kill or delete partial receives. The coordinator stops on failed gates and does not intentionally interrupt unrelated replication.

To roll back task filtering, first establish that the affected native task has stopped; restore its recorded entry in `prior-task-filters.json`. Retain all snapshots, protected manifests, keys, verification receipts and partial receive state for diagnosis. A completed incremental copy adds a recovery point and requires no rollback of production data. Keep automatic acceptance separate from any authority to cut over.

Final cutover remains a separate coordinated operation: quiesce writers, apply the final small working-copy delta, refresh independent recovery to that exact final point, switch shares and dependent consumers, validate services and recovery, then restore maintenance schedules. Keep original plaintext datasets and their held snapshots until explicit acceptance criteria are satisfied. No source destruction or service shutdown occurred in this recovery-refresh phase.
