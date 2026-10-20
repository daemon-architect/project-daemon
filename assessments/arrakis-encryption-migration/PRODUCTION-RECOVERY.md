# Ongoing recovery after encrypted production cutover

The migration checkpoint protected the cutover state, but the eight native Caladan replication tasks still referenced the retained, read-only original datasets and had no automatic schedule. They did not protect subsequent production writes. The follow-up switches those existing tasks to the encrypted production tree without replacing destination datasets or deleting history.

## Implementation and dependencies

- Source: Arrakis `Datastore00/encrypted`, eight roots and thirteen datasets.
- Destination: Caladan `caladan/enterprise/arrakis-recovery/production`, independently encrypted under Caladan's native key, read-only.
- Existing native SSH credentials remain in the appliance credential store. They are not included here. The restricted source account receives only ZFS send/hold/release delegation on the eight encrypted roots; it has no administrative roles or passwordless sudo.
- Arrakis native recursive snapshot task 1 runs daily at midnight, retains snapshots for 30 days and excludes retained original roots.
- Planned schedule after acceptance: native Caladan tasks 2–9 pull daily at 01:00 through 01:35, five minutes apart, in the appliance timezone. This schedule is NOT enabled at this checkpoint. Once enabled, native scheduling will operate independently of chat sessions.
- Snapshot selection includes the common migration baseline, verified production transition snapshots and the existing `auto-YYYY-MM-DD_HH-MM` naming convention.
- No from-scratch replacement, no destination history deletion, no original-source deletion. The existing one-minute capacity/health guard retains its task-name dependencies and 2 TiB destination reserve. It disables unsafe tasks and requests termination of only scoped resumable receivers; recovery from a guard stop requires review.

The installed replication engine chooses raw encrypted sends when source properties are preserved. It cannot re-encrypt that raw stream under the destination's independent key. These tasks therefore use `properties: false`, retaining encrypted SSH transport and destination encryption. Existing destination properties remain in place. Newly introduced child datasets need a separate property/ACL and restore review; this acceptance covers the existing thirteen datasets.

## Evidence and execution

Read [production-recovery-acceptance.json](production-recovery-acceptance.json) for observed results and limits. Current status is PARTIAL: six jobs succeeded and eleven of thirteen destination snapshot GUIDs match. Tasks 7 and 8 have middleware jobs still RUNNING, historical task summaries, and no new destination snapshot. Automatic approval review blocked re-dispatch because it could overlap an existing job. All automatic schedules remain disabled. Do not interpret the included acceptance script as proof it completed. The initial ISO pilot verified incremental ancestry, matching snapshot GUID, destination encryption, read-only state and pool health before wider rollout.

Actual one-shot implementation:

```bash
cd /home/operator/daemon-ops
python3 arrakis-encryption-migration/production_recovery_pilot.py
python3 arrakis-encryption-migration/production_recovery_transition.py
python3 arrakis-encryption-migration/production_recovery_accept.py
```

These are environment-specific transition procedures, **not recurring jobs or commands to rerun on an already transitioned deployment**. They depend on the existing `tls_logging` and `caladan-migration/access.py` authorized transports, installed TrueNAS middleware, native tasks, delegated account, common baseline and matching target tree. Provision those independently on a new environment; do not reuse identities or key material. The checkpoint-directory guard deliberately refuses a second transition.

The transition creates a coherent recursive source snapshot, checks delegated incremental estimates for every dataset, caps the initial estimated transfer at 2 GiB, checks destination reserve and unchanged targets, checkpoints changed configuration fields locally, changes only selected task fields and starts native copies. Acceptance requires all eight jobs to succeed, thirteen matching snapshot GUIDs, unchanged target encryption roots, unlocked/read-only datasets, healthy pool and a fresh healthy guard before schedules are enabled. A schedule-update failure disables the schedules enabled by that invocation.

## Operations, rollback and limits

Use native replication task history and the Phoenix work queue to inspect results. The guard receipt is `/var/run/daemon-arrakis-replication-guard.json` on Caladan. Private transition checkpoints are under `/home/truenas_admin/.daemon-production-recovery-transition/`; they contain only selected settings and snapshot metadata, not exported appliance credentials.

To stop future scheduled copies, set tasks 2–9 `auto: false` through the native replication interface. Wait for any active job to finish; do not delete snapshots or roll back destination datasets. If a configuration rollback is necessary, restore only the changed fields from `before.json` through `replication.update` after reviewing job state. That restores the earlier migration task configuration, **not ongoing production protection**. Production mounts and shares were not changed by this follow-up.

The manual initial run verifies replication; the next clock-triggered execution remains separately observable. Matching snapshot GUIDs establish stream ancestry, not a full file-content scan or an application restore test. Daily snapshots imply up to roughly one day of recovery-point lag plus transfer time. Forge's later backup jobs are included in the following midnight snapshot.

Capacity is still constrained by retained originals and the encrypted aggregate quota. No claim of unlimited retention or capacity is made. Existing destination history remains preserved; review retention and source retirement separately before the reserve is exhausted. Do not raise quotas or remove originals merely because replication passed.
