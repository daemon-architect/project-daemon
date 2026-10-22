# Arrakis encrypted working-data phase

> **Status reconciled 22 October 2026:** **Historical migration-phase record.** Production migration, scheduled recovery acceptance and subsequent original retirement are complete. The phase-local pending statements below describe the earlier checkpoint, not the current backlog. See [final retirement acceptance](../../implementations/verified-original-retirement/README.md) and [rolling verification](../../implementations/rolling-recovery-retention/README.md). Do not rerun one-time migration/deletion commands from an old phase record. [Current delivery status](../../docs/CURRENT-STATUS.md).

This phase is separate from the completed encrypted recovery copy on Caladan. It creates new working datasets on Arrakis and retains every original dataset. It does not switch production paths or authorize deletion.

## Gates and verified mechanism

- All eight Caladan recovery roots passed snapshot/property/ACL gates; representative content and a full backup archive passed separate checks.
- An isolated controller restore from the new recovery copy must pass, with no NICs or passthrough, and the test guest must be removed before the copy starts. Its receipt is the acceptance evidence; staging an archive alone is insufficient.
- The new empty Arrakis encryption root uses AES-256-GCM, a separately generated key, native TrueNAS key retention, and a 12 TiB staging quota. The key was verified through the native encryption summary. CMS-encrypted recovery copies are root-only on CTRL and Forge; a controller-side decryption round trip passed. No raw key is published.
- An exact disposable rehearsal verified initial and incremental single-snapshot transfers, file content, ownership, mode, user xattrs, NFSv4 ACLs, inherited encryption and child record size. Older snapshots were deliberately excluded. Synthetic datasets and their test key were removed.

`zfs send -R` preserves snapshot history, which would exceed the working-copy space plan. This worker instead enumerates each filesystem and sends its one held snapshot with `-p -L -c`, maintaining the hierarchy without replaying old history. See the [OpenZFS send documentation](https://openzfs.github.io/openzfs-docs/man/master/8/zfs-send.8.html). Historical snapshots remain in the originals and encrypted Caladan recovery copy.

## Actual worker and operations

[local_copy_worker.py](local_copy_worker.py) is the executable copy implementation. It runs as a hash-pinned disabled native cron task invoked once, independent of the interactive session. It acquires a single-worker lock and refuses unreviewed volume datasets. It creates held recursive source snapshots, then performs individual resumable receives into the separate encrypted parent. Every receive remains unmounted and read-only. Source/target snapshot GUID, encryption root, partial-receive status and selected filesystem properties are checked after every stream.

Private target configuration is `/var/lib/daemon/arrakis-local-encryption/config.json`; plan, worker and state are root-only in the same directory. The plan includes operational dataset paths and must remain private. Never copy it wholesale into Git. Input schema:

```json
{
  "pool": "<SOURCE_POOL>",
  "encrypted_parent": "<SOURCE_POOL>/encrypted",
  "roots": ["<APPROVED_ROOT_1>", "<APPROVED_ROOT_2>"],
  "restore_gate_passed": false,
  "key_gate_passed": false
}
```

Populate the target configuration only after obtaining the actual restore and key receipts; false gates intentionally prevent execution. The deployed launcher additionally retains the restore receipt and its hash. Copy current data only; do not substitute recursive send flags or force-receive flags.

On the NAS, from an authorized root console, the native API launch pattern for an already installed and reviewed worker is:

```python
import hashlib, pathlib, shlex
from truenas_api_client import Client
p = pathlib.Path('/var/lib/daemon/arrakis-local-encryption/local_copy_worker.py')
digest = hashlib.sha256(p.read_bytes()).hexdigest()
body = ('import pathlib,hashlib;p=pathlib.Path(' + repr(str(p)) +
        ');b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==' +
        repr(digest) + ';exec(compile(b,str(p),"exec"))')
with Client(log_py_exceptions=False) as c:
    job = c.call('cronjob.create', {
        'user': 'root', 'command': 'python3 -c ' + shlex.quote(body),
        'description': 'Guarded current-data encryption copy; no cutover',
        'enabled': False, 'stdout': False, 'stderr': False})
    c.call('cronjob.run', job['id'])
```

Do not create another job when one already exists or is running. Use the recorded job ID and inspect state first. The worker refuses concurrent execution. Native cron removes literal newlines from commands; keep the command itself on one line and execute the pinned file, as above.

The guard checks pool ONLINE health, available encryption keys, a 2 TiB pool reserve and 256 GiB remaining staging-quota space. During a stream it checks approximately every ten seconds. Failure stops only child processes it launched, retains partial receive state and writes STOP. It never changes shares, destroys originals, force-receives, releases holds or automatically approves cutover. Resume requires diagnosis, an unchanged plan and the original native receive token. The byte counter covers observed sender writes in this worker run; it is not a durable verified-content count or an exact ETA.

Local state inspection:

```bash
python3 -c 'import json,pathlib; d=json.loads(pathlib.Path("/var/lib/daemon/arrakis-local-encryption/current.json").read_text()); print({k:d.get(k) for k in ["state","completed","total","current_root","written_stream_bytes","observed_at"]})'
```

For a deliberate stop, verify the recorded worker PID, process start ticks and boot ID against the live process before sending SIGTERM to that worker. Its signal handler stops its own children and preserves partial data. Do not use broad process-name kills. The native replication job-abort API is not the stop mechanism for this worker.

## Monitoring and rollback

[local_copy_incidents.py](local_copy_incidents.py) converts unavailable monitoring, STOP, stale heartbeat and completed-but-unverified state into the existing Phoenix migration alerts. Alerts do not restart the worker. Integration retains a rollback checkpoint of the collector and incident module. The recovery-copy observation remains separate from the working-copy phase.

Rollback before cutover is to stop the worker and keep using the original datasets and existing shares. Preserve encrypted copies, source holds, plans and keys for diagnosis. Do not delete partial state merely to restart a stream. Once all initial streams pass, local content and permission acceptance, application quiescence, final incremental synchronization, dependent share/client changes and service validation are still required.

## Deployment checkpoint — 19 October 2026

The isolated controller restored from the encrypted Caladan snapshot passed boot, guest-agent and protected recovery-recipient checks with zero NICs. The test VM, temporary copied archive, native staging job and worker were removed. The first restore attempt exposed Proxmox's requirement for the original vzdump filename; its empty stopped test configuration was removed before the successful retry. A native cron command also required newline-safe wrapping. Neither issue changed production guests or data.

The guarded working copy started after these gates passed. It covers thirteen filesystems under eight roots. Native dry-run estimates total 10,922,937,743,456 bytes for the initial held snapshots, excluding subsequent final-sync writes. The first five filesystem receives passed their snapshot and property checks; the larger VM copy is in progress at this checkpoint. Transfer progress is not completion of production encryption.

Phoenix's existing collector and incident model now track the separate working-copy phase. Six alert tests passed. New key material and migration worker/configuration/plan coverage were captured by the existing encrypted off-NAS configuration backup; archive integrity and decryption round-trip checks passed with no retained plaintext archive. The backup coverage patch is [included](config-backup-migration.patch).

Before final production cutover, refresh the encrypted Caladan recovery copy to the final synchronized source point and verify that additional recovery coverage. Retain the original datasets, held snapshots and working-copy recovery records until service and restore acceptance are complete. Do not mistake the earlier completed recovery snapshot for protection of later writes.

## Temporary snapshot exclusion during staging

The nightly recursive source-pool snapshot task also covered the newly created encrypted staging subtree. Exclude that subtree during copying so destination-only scheduled snapshots do not complicate the final incremental receive. Keep original datasets on the existing schedule and retention policy. This exclusion does not remove snapshots or stop the copy.

The deployed change used the native TrueNAS API, saved the complete previous task definition in the root-only migration directory, and verified that dataset scope, recursive behavior, enabled state, schedule, retention, naming schema and allow-empty setting were unchanged. See `snapshot-staging-exclusion.json`. The initial held source snapshots and received matching snapshots remain intact.

To inspect and reproduce the scoped change from an authorized root Python session on the NAS:

```python
import json, os
from pathlib import Path
from truenas_api_client import Client
base = Path('/var/lib/daemon/arrakis-local-encryption')
config = json.loads((base / 'config.json').read_text())
with Client(log_py_exceptions=False) as client:
    tasks = client.call('pool.snapshottask.query')
    matches = [t for t in tasks if t.get('enabled') and t.get('recursive')
               and t.get('dataset') == config['pool']]
    assert len(matches) == 1, 'Review unexpected snapshot task scope'
    task = matches[0]
    excluded = list(task.get('exclude') or [])
    if config['encrypted_parent'] not in excluded:
        previous = base / 'snapshot-task-before-staging-exclusion.json'
        assert not previous.exists(), 'Review the existing rollback record'
        os.umask(0o077)
        previous.write_text(json.dumps(task, indent=2, default=str))
        previous.chmod(0o600)
        client.call('pool.snapshottask.update', task['id'],
                    {'exclude': excluded + [config['encrypted_parent']]})
    verified = client.call('pool.snapshottask.query', [['id', '=', task['id']]])[0]
    assert config['encrypted_parent'] in verified['exclude']
    for field in ['dataset', 'recursive', 'enabled', 'schedule',
                  'lifetime_value', 'lifetime_unit', 'naming_schema', 'allow_empty']:
        assert verified.get(field) == task.get(field)
```

Before the final incremental receive, compare destination snapshot history with the held base snapshot; the exclusion does not prove that no unrelated snapshot already exists. Stop for review if unexpected history or writes are present. Never substitute a force receive.

After production cutover acceptance, remove only this temporary exclusion through `pool.snapshottask.update`, preserving any other current exclusions, then verify that the encrypted production datasets are included in scheduled snapshots. Do not blindly restore the entire old task definition over later legitimate changes. Before cutover, rollback of this safeguard is removal of the same exclusion, but doing so restores the destination-history risk. Final snapshot-policy acceptance remains pending until cutover.
