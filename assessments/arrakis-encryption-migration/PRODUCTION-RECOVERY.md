# Ongoing recovery after encrypted production cutover

> **Status reconciled 22 October 2026:** **Historical migration-phase record.** Production migration, scheduled recovery acceptance and subsequent original retirement are complete. The phase-local pending statements below describe the earlier checkpoint, not the current backlog. See [final retirement acceptance](../../implementations/verified-original-retirement/README.md) and [rolling verification](../../implementations/rolling-recovery-retention/README.md). Do not rerun one-time migration/deletion commands from an old phase record. [Current delivery status](../../docs/CURRENT-STATUS.md).

The migration checkpoint protected the cutover state, but the eight native Caladan replication tasks still referenced the retained, read-only original datasets and had no automatic schedule. They did not protect subsequent production writes. The follow-up switches those existing tasks to the encrypted production tree without replacing destination datasets or deleting history.

## Implementation and dependencies

- Source: Arrakis `Datastore00/encrypted`, eight roots and thirteen datasets.
- Destination: Caladan `caladan/enterprise/arrakis-recovery/production`, independently encrypted under Caladan's native key, read-only.
- Existing native SSH credentials remain in the appliance credential store. They are not included here. The restricted source account receives only ZFS send/hold/release delegation on the eight encrypted roots; it has no administrative roles or passwordless sudo.
- Arrakis native recursive snapshot task 1 runs daily at midnight, retains snapshots for 30 days and excludes retained original roots.
- Native Caladan tasks 2–9 are enabled to pull daily at 01:00 through 01:35, five minutes apart, America/New_York. Native scheduling operates independently of chat sessions. The first clock-triggered execution has not yet been observed.
- Snapshot selection includes the common migration baseline, verified production transition snapshots and the existing `auto-YYYY-MM-DD_HH-MM` naming convention.
- No from-scratch replacement, no destination history deletion, no original-source deletion. The existing one-minute capacity/health guard retains its task-name dependencies and 2 TiB destination reserve. It disables unsafe tasks and requests termination of only scoped resumable receivers; recovery from a guard stop requires review.

The installed replication engine chooses raw encrypted sends when source properties are preserved. It cannot re-encrypt that raw stream under the destination's independent key. These tasks therefore use `properties: false`, retaining encrypted SSH transport and destination encryption. Existing destination properties remain in place. Newly introduced child datasets need a separate property/ACL and restore review; this acceptance covers the existing thirteen datasets.

## Evidence and execution

Read [production-recovery-acceptance.json](production-recovery-acceptance.json) for observed results and limits. Current status is VERIFIED INITIAL COPY: all eight jobs succeeded and all thirteen destination snapshot GUIDs match. Daily schedules are enabled. The earlier two blocked jobs were resolved with serialized dispatch after identifying and reproducing an installed scheduler pending-list overwrite. The initial ISO pilot verified incremental ancestry, matching snapshot GUID, destination encryption, read-only state and pool health before wider rollout.

Actual one-shot implementation:

```bash
cd /home/operator/daemon-ops
python3 arrakis-encryption-migration/production_recovery_pilot.py
python3 arrakis-encryption-migration/production_recovery_transition.py
python3 arrakis-encryption-migration/production_recovery_step.py  # repeat after each preceding job succeeds
python3 arrakis-encryption-migration/production_recovery_accept.py
```

These are environment-specific transition procedures, **not recurring jobs or commands to rerun on an already transitioned deployment**. They depend on the existing `tls_logging` and `caladan-migration/access.py` authorized transports, installed TrueNAS middleware, native tasks, delegated account, common baseline and matching target tree. Provision those independently on a new environment; do not reuse identities or key material. The checkpoint-directory guard deliberately refuses a second transition.

The transition creates a coherent recursive source snapshot, checks delegated incremental estimates for every dataset, caps the initial estimated transfer at 2 GiB, checks destination reserve and unchanged targets, checkpoints changed configuration fields locally, changes only selected task fields and starts the first native copy. The step command submits at most one subsequent task, refuses to advance while any job is unfinished/failed, checks the guard, and locks its checkpoint against competing launchers. Acceptance requires all eight jobs to succeed, thirteen matching snapshot GUIDs, unchanged target encryption roots, unlocked/read-only datasets, healthy pool and a fresh healthy guard before schedules are enabled. A schedule-update failure disables the schedules enabled by that invocation.

## Operations, rollback and limits

Use native replication task history and the Phoenix work queue to inspect results. The guard receipt is `/var/run/daemon-arrakis-replication-guard.json` on Caladan. Private transition checkpoints are under `/home/truenas_admin/.daemon-production-recovery-transition/`; they contain only selected settings and snapshot metadata, not exported appliance credentials.

To stop future scheduled copies, set tasks 2–9 `auto: false` through the native replication interface. Wait for any active job to finish; do not delete snapshots or roll back destination datasets. If a configuration rollback is necessary, restore only the changed fields from `before.json` through `replication.update` after reviewing job state. That restores the earlier migration task configuration, **not ongoing production protection**. Production mounts and shares were not changed by this follow-up.

The manual initial run verifies replication; the next clock-triggered execution remains separately observable. Matching snapshot GUIDs establish stream ancestry, not a full file-content scan or an application restore test. Daily snapshots imply up to roughly one day of recovery-point lag plus transfer time. Forge's later backup jobs are included in the following midnight snapshot.

Capacity is still constrained by retained originals and the encrypted aggregate quota. No claim of unlimited retention or capacity is made. Existing destination history remains preserved; review retention and source retirement separately before the reserve is exhausted. Do not raise quotas or remove originals merely because replication passed.

## Scheduler failure and correction

The installed `zettarepl.scheduler.scheduler.Scheduler.interrupt()` assigns `self.interrupt_tasks = tasks`; it does not append. Closely spaced manual `replication.run` requests can overwrite pending requests before the scheduler consumes them. Middleware jobs then wait for task events without an actual transfer starting. That explains the observed old task timestamps, absent new snapshots, no active transfer processes and waiting jobs. A test against the installed class with fake clocks reproduced burst overwrite and confirmed serial consumption preserves both requests; it never invoked storage operations.

The log copy was re-dispatched alone after checking no transfer was active; both the retry and original waiting job then succeeded. Only afterward was the home copy dispatched, which also resolved its original waiter. No service restart or disk rollback was used. The transition implementation now starts only its first task; `production_recovery_step.py` gates each subsequent request on all prior job successes. The daily native schedules use distinct minutes. The product's installed scheduler source was not patched.

See [scheduler test receipt](production-recovery-scheduler-test.json). This is an installed-version observation, not a claim that every TrueNAS version has this behavior. If middleware jobs are lost across a reboot, inspect task history and snapshot GUIDs; do not blindly retry based solely on an old checkpoint job ID.

## Post-cutover metadata monitor correction

The five-minute metadata monitor originally assumed every replication source was `Datastore00/<root>`. Switching tasks to `Datastore00/encrypted/<root>` made it incorrectly derive a destination containing `encrypted/`, so its assertion emitted `CHECK_FAILED` despite successful copies. Normalize only that known live prefix back to the retained manifest namespace; continue asserting the exact configured destination and checking every original snapshot GUID, filesystem property, encryption, read-only state and partial-receive state.

The corrected live check passed all eight roots and 346 retained snapshots with zero missing snapshots, GUID mismatches or property issues. Its phase is `production_recovery` and successful state is `RECOVERY_METADATA_VERIFIED`. The manifest remains historical and unchanged. The result explicitly does not establish current backup freshness or application restore readiness. Phoenix no longer displays the failed-verification incident, and any real subsequent failure remains actionable without obsolete cutover instructions.

Implementation: `completion_verifier.py`, `migration_incidents.py`, and the rollback-preserving, hash-pinned installer `fix_production_verifier.py`. Six metadata tests include encrypted-source mapping and GUID failure rejection; eight incident tests cover health/failure behavior. Receipts: `production-metadata-verification.json` and `production-metadata-dashboard.json`. The existing five-minute schedule is preserved. Rollback copies of the previous verifier and cron command are retained locally alongside the verifier under timestamped `verifier-before-production-*` directories. Restore both the script and its pinned command together if rollback is required.

## Follow-up acceptance

[Unattended verification, isolated controller restore and measured retention review](POST-MIGRATION-VERIFICATION.md).
